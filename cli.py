"""
ACOG Quality Pipeline CLI

Commands:
  collect   — run all adapters and insert records into SQLite
  transform — link providers to facilities
  score     — compute scores for all entities
  push      — push scores to Supabase
  run       — full pipeline (collect + transform + score + optionally push + optionally export)
  query     — look up an entity by ID or name and print a scorecard
  export    — export an entity scorecard as JSON or CSV
"""

import csv
import io
import json
import logging
import sys

import click

from pipeline.db import (
    get_all_facilities,
    get_entity_score,
    init_db,
    insert_affiliations,
    insert_entity_score,
    insert_metric_records,
    upsert_state_status,
)
from pipeline.models import DomainScore, EntityScore
from pipeline.scoring import (
    apply_tier_multiplier,
    compute_composite_score,
    compute_domain_score,
    compute_raw_score,
    DOMAIN_WEIGHTS,
)
from pipeline.transform import load_guidelines_catalog, run_transform

logging.basicConfig(level=logging.WARNING, format="%(levelname)s: %(message)s")
logger = logging.getLogger(__name__)

DOMAIN_GUIDELINE_COUNTS = {
    "labor_delivery": 10,
    "prenatal": 10,
    "maternal_safety": 8,
    "postpartum": 6,
    "gynecologic": 6,
    "equity_mental_health": 5,
}

DEFAULT_DB_PATH = "data/acog_scores.db"

# ---------------------------------------------------------------------------
# Shared scoring logic
# ---------------------------------------------------------------------------


def score_all_entities(conn) -> int:
    """
    Score every entity that has metric_records in *conn*.

    Steps:
    1. Load the guidelines catalog.
    2. Read all metric_records rows from the DB.
    3. Group rows by entity_id.
    4. For each entity: score each guideline, insert into guideline_scores,
       compute domain scores, compute composite, insert entity_score.

    Returns the number of entities that were scored (composite is not None).
    """
    guidelines = load_guidelines_catalog()
    guideline_map = {g.guideline_id: g for g in guidelines}

    rows = conn.execute(
        "SELECT * FROM metric_records"
    ).fetchall()

    # Group by entity_id
    entities: dict[str, list] = {}
    for row in rows:
        r = dict(row)
        entities.setdefault(r["entity_id"], []).append(r)

    scored_count = 0

    for entity_id, records in entities.items():
        entity_type = records[0]["entity_type"]
        entity_name = records[0]["entity_name"]

        # Score each guideline record
        guideline_scores: list[dict] = []
        for rec in records:
            gid = rec["guideline_id"]
            config = guideline_map.get(gid)
            if config is None:
                continue
            raw = compute_raw_score(rec["metric_value"], config)
            adjusted = apply_tier_multiplier(raw, rec["data_tier"])
            gs = {
                "entity_id": entity_id,
                "entity_type": entity_type,
                "guideline_id": gid,
                "domain": rec["domain"],
                "raw_score": raw,
                "adjusted_score": adjusted,
                "data_tier": rec["data_tier"],
                "score_basis": "direct",
                "metric_value": rec["metric_value"],
                "benchmark_value": rec.get("benchmark_value"),
                "clinical_weight": config.clinical_weight,
            }
            guideline_scores.append(gs)
            # Upsert into guideline_scores table
            conn.execute(
                """INSERT OR REPLACE INTO guideline_scores
                   (entity_id, entity_type, guideline_id, domain,
                    raw_score, adjusted_score, data_tier, score_basis,
                    metric_value, benchmark_value)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    gs["entity_id"],
                    gs["entity_type"],
                    gs["guideline_id"],
                    gs["domain"],
                    gs["raw_score"],
                    gs["adjusted_score"],
                    gs["data_tier"],
                    gs["score_basis"],
                    gs["metric_value"],
                    gs["benchmark_value"],
                ),
            )
        conn.commit()

        # Group guideline scores by domain
        by_domain: dict[str, list] = {}
        for gs in guideline_scores:
            by_domain.setdefault(gs["domain"], []).append(gs)

        # Compute domain scores
        domain_scores: dict[str, DomainScore] = {}
        for domain, domain_gs in by_domain.items():
            total = DOMAIN_GUIDELINE_COUNTS.get(domain, len(domain_gs))
            ds = compute_domain_score(domain, domain_gs, total)
            if ds is not None:
                domain_scores[domain] = ds

        # Compute composite
        composite, coverage = compute_composite_score(domain_scores, DOMAIN_WEIGHTS)

        entity = EntityScore(
            entity_id=entity_id,
            entity_type=entity_type,
            entity_name=entity_name,
            composite_score=composite,
            domain_scores=domain_scores,
            coverage_pct=coverage if coverage is not None else 0.0,
            score_basis="direct",
        )
        insert_entity_score(conn, entity)

        if composite is not None:
            scored_count += 1

    return scored_count


# ---------------------------------------------------------------------------
# CLI group
# ---------------------------------------------------------------------------


@click.group()
def cli():
    """ACOG Quality Pipeline CLI."""


# ---------------------------------------------------------------------------
# collect
# ---------------------------------------------------------------------------


@cli.command()
@click.option("--db-path", default=DEFAULT_DB_PATH, show_default=True, help="SQLite DB path")
def collect(db_path):
    """Run all adapters and insert metric records into SQLite."""
    from pipeline.adapters.leapfrog import LeapfrogAdapter
    from pipeline.adapters.cms import CMSAdapter
    from pipeline.adapters.cdc_wonder import CDCWonderAdapter
    from pipeline.adapters.nppes import NPPESAdapter

    conn = init_db(db_path)

    adapters = [LeapfrogAdapter(), CMSAdapter(), CDCWonderAdapter()]
    all_records = []
    for adapter in adapters:
        records = adapter.run()
        all_records.extend(records)
        click.echo(f"  [{adapter.name}] {len(records)} records")

    insert_metric_records(conn, all_records)
    click.echo(f"Collected {len(all_records)} total metric records → {db_path}")
    conn.close()


# ---------------------------------------------------------------------------
# transform
# ---------------------------------------------------------------------------


@cli.command()
@click.option("--db-path", default=DEFAULT_DB_PATH, show_default=True, help="SQLite DB path")
def transform(db_path):
    """Link providers to facilities (entity resolution)."""
    from pipeline.adapters.leapfrog import LeapfrogAdapter
    from pipeline.adapters.cms import CMSAdapter
    from pipeline.adapters.cdc_wonder import CDCWonderAdapter
    from pipeline.adapters.nppes import NPPESAdapter

    conn = init_db(db_path)

    # Re-collect facility records for linking
    facility_adapters = [LeapfrogAdapter(), CMSAdapter(), CDCWonderAdapter()]
    facility_records = []
    for adapter in facility_adapters:
        facility_records.extend(adapter.run())

    nppes = NPPESAdapter()
    providers = nppes.collect()

    all_records = run_transform(facility_records, providers)
    insert_metric_records(conn, all_records)
    click.echo(
        f"Transform complete: {len(facility_records)} facility + "
        f"{len(all_records) - len(facility_records)} provider = {len(all_records)} total → {db_path}"
    )
    conn.close()


# ---------------------------------------------------------------------------
# score
# ---------------------------------------------------------------------------


@cli.command()
@click.option("--db-path", default=DEFAULT_DB_PATH, show_default=True, help="SQLite DB path")
def score(db_path):
    """Compute scores for all entities in the database."""
    conn = init_db(db_path)
    count = score_all_entities(conn)
    click.echo(f"Scored {count} entities → {db_path}")
    conn.close()


# ---------------------------------------------------------------------------
# push
# ---------------------------------------------------------------------------


@cli.command()
@click.option("--db-path", default=DEFAULT_DB_PATH, show_default=True, help="SQLite DB path")
def push(db_path):
    """Push entity scores to Supabase."""
    from pipeline.push import format_facility_for_supabase, format_provider_for_supabase, push_to_supabase
    from pipeline.models import DomainScore as DS

    conn = init_db(db_path)
    all_rows = conn.execute("SELECT * FROM entity_scores").fetchall()

    facilities = []
    providers = []
    for row in all_rows:
        r = dict(row)
        r["domain_scores"] = json.loads(r["domain_scores"])
        # Reconstruct minimal EntityScore-like object for formatters
        domain_scores = {
            d: DS(
                domain=d,
                score=v.get("score", 0.0),
                coverage_pct=v.get("coverage_pct", 0.0),
                guideline_count=v.get("guideline_count", 0),
                t1_count=v.get("t1", 0),
                t2_count=v.get("t2", 0),
                t3_count=v.get("t3", 0),
            )
            for d, v in r["domain_scores"].items()
        }

        class _Entity:
            pass

        e = _Entity()
        e.entity_id = r["entity_id"]
        e.entity_type = r["entity_type"]
        e.entity_name = r["entity_name"]
        e.composite_score = r["composite_score"]
        e.domain_scores = domain_scores
        e.coverage_pct = r["coverage_pct"]
        e.score_basis = r["score_basis"]

        if r["entity_type"] == "facility":
            facilities.append(format_facility_for_supabase(e))
        else:
            providers.append(format_provider_for_supabase(e))

    push_to_supabase(facilities, providers)
    click.echo(f"Pushed {len(facilities)} facilities and {len(providers)} providers to Supabase.")
    conn.close()


# ---------------------------------------------------------------------------
# run
# ---------------------------------------------------------------------------


@cli.command()
@click.option("--db-path", default=DEFAULT_DB_PATH, show_default=True, help="SQLite DB path")
@click.option("--skip-push", is_flag=True, default=False, help="Skip pushing to Supabase")
@click.option("--export-snapshots", is_flag=True, default=False, help="Export step snapshots")
@click.option("--real-data", is_flag=True, default=False, help="Use real data adapters (DPH PDF, etc.)")
@click.option("--state", default="MA", show_default=True, help="State code (e.g. MA, TX) or ALL")
@click.option("--national-only", is_flag=True, default=False, help="Only run national adapters")
@click.option("--skip-utilization", is_flag=True, default=False, help="Skip utilization scoring (Dimensions 2-5)")
@click.option("--refresh-cms", is_flag=True, default=False, help="Force re-fetch CMS billing data from API")
def run(db_path, skip_push, export_snapshots, real_data, state, national_only, skip_utilization, refresh_cms):
    """Full pipeline: collect → transform → score → (export) → (push)."""
    import os
    from pipeline.adapters.leapfrog import LeapfrogAdapter
    from pipeline.adapters.cms import CMSAdapter
    from pipeline.adapters.cdc_wonder import CDCWonderAdapter
    from pipeline.adapters.nppes import NPPESAdapter
    from pipeline.states import get_state_adapter, list_active_states
    from pipeline.entity_resolution import resolve_affiliations
    from pipeline.provider_scoring import compute_provider_scores

    # Ensure DB directory exists
    db_dir = os.path.dirname(db_path)
    if db_dir:
        os.makedirs(db_dir, exist_ok=True)

    conn = init_db(db_path)

    # --- Step 1: Collect national adapters ---
    click.echo("Step 1: Collecting data...")
    facility_adapters = [LeapfrogAdapter(), CMSAdapter(), CDCWonderAdapter()]

    # Optionally add real data adapters
    if real_data:
        try:
            from pipeline.adapters.real_leapfrog import RealDPHAdapter
            facility_adapters.append(RealDPHAdapter())
            click.echo("  [real_data] DPH Birth Report adapter enabled")
        except Exception as e:
            click.echo(f"  [real_data] Could not load DPH adapter: {e}")

    raw_data = {}
    facility_records = []
    for adapter in facility_adapters:
        rows = adapter.collect()
        raw_data[adapter.name] = rows
        records = adapter.run()
        facility_records.extend(records)
        click.echo(f"  [{adapter.name}] {len(records)} records")

    # --- Step 1b: Run state adapter(s) ---
    # State adapters return raw dicts (not MetricRecord objects) — collect
    # separately so they don't pollute the MetricRecord-typed facility_records.
    state_raw_records = []  # list[dict] from state parsers
    state_adapters_run: list = []
    if not national_only:
        states_to_run = list_active_states() if state.upper() == "ALL" else [state.upper()]
        for state_code in states_to_run:
            try:
                state_adapter = get_state_adapter(state_code)
                s_records = state_adapter.run()
                state_raw_records.extend(s_records)
                state_adapters_run.append(state_adapter)
                click.echo(f"  [{state_adapter.state_name}] {len(s_records)} state records")
            except KeyError as e:
                click.echo(f"  [WARNING] {e}")

    nppes = NPPESAdapter()
    providers = nppes.collect()

    # --- Step 2: Entity resolution ---
    click.echo("Step 2: Resolving entity affiliations...")
    # Build facility list for entity resolution from MetricRecord facility_records
    # (which have .entity_id attribute access).
    facility_list = [
        {"ccn": r.entity_id, "npi": r.entity_id, "name": r.entity_name,
         "street": "", "city": "", "zip": ""}
        for r in facility_records
    ]
    # Deduplicate by CCN
    seen_ccns: set[str] = set()
    unique_facilities = []
    for f in facility_list:
        if f["ccn"] not in seen_ccns:
            seen_ccns.add(f["ccn"])
            unique_facilities.append(f)

    affiliations = resolve_affiliations(providers, unique_facilities)
    insert_affiliations(conn, affiliations)
    click.echo(f"  {len(affiliations)} affiliations resolved and stored")

    # --- Step 3: Transform ---
    click.echo("Step 3: Transforming data...")
    all_records = run_transform(facility_records, providers)
    insert_metric_records(conn, all_records)
    click.echo(f"  {len(all_records)} total metric records inserted")

    # --- Step 4: Score facilities ---
    click.echo("Step 4: Scoring facilities...")
    count = score_all_entities(conn)
    click.echo(f"  {count} entities scored")

    # --- Step 4b: Score providers ---
    click.echo("Step 4b: Scoring providers...")
    # Load facility scores from DB
    from pipeline.models import EntityScore as _ES, DomainScore as _DS
    facility_score_rows = conn.execute(
        "SELECT * FROM entity_scores WHERE entity_type = 'facility'"
    ).fetchall()
    facility_scores: dict[str, _ES] = {}
    for row in facility_score_rows:
        r = dict(row)
        ds_raw = json.loads(r["domain_scores"])
        domain_scores = {
            d: _DS(
                domain=d,
                score=v.get("score", 0.0),
                coverage_pct=v.get("coverage_pct", 0.0),
                guideline_count=v.get("guideline_count", 0),
                t1_count=v.get("t1", 0),
                t2_count=v.get("t2", 0),
                t3_count=v.get("t3", 0),
            )
            for d, v in ds_raw.items()
        }
        facility_scores[r["entity_id"]] = _ES(
            entity_id=r["entity_id"],
            entity_type=r["entity_type"],
            entity_name=r["entity_name"],
            composite_score=r["composite_score"],
            domain_scores=domain_scores,
            coverage_pct=r["coverage_pct"],
            score_basis=r["score_basis"],
        )

    provider_info = {p["npi"]: {"name": p.get("name", p["npi"])} for p in providers}
    provider_scores = compute_provider_scores(affiliations, facility_scores, provider_info)
    for p_score in provider_scores.values():
        insert_entity_score(conn, p_score)
    click.echo(f"  {len(provider_scores)} provider scores computed")

    # --- Step 5: Utilization scoring ---
    if not skip_utilization:
        click.echo("Step 5: Computing utilization scores...")
        try:
            from pipeline.adapters.cms_physician import CMSPhysicianAdapter
            from pipeline.utilization_scoring import score_all_utilization

            cms_adapter = CMSPhysicianAdapter()
            billing_data = cms_adapter.fetch(state=state, force_refresh=refresh_cms)
            click.echo(f"  [cms_physician] {len(billing_data)} billing records loaded")

            util_count = score_all_utilization(
                conn, billing_data, providers, state=state
            )
            click.echo(f"  {util_count} providers scored across 4 utilization dimensions")
        except Exception as e:
            click.echo(f"  [WARNING] Utilization scoring failed: {e}")
            click.echo("  ACOG scores are unaffected. Continuing...")
    else:
        click.echo("Step 5: Skipped (--skip-utilization)")

    # Record state status in DB
    for sa in state_adapters_run:
        upsert_state_status(
            conn,
            state_code=sa.state_code,
            state_name=sa.state_name,
            status="active",
            facility_count=len(unique_facilities),
            provider_count=len(provider_scores),
        )

    # --- Step 5 (optional): Export snapshots ---
    if export_snapshots:
        click.echo("Step 5: Exporting snapshots...")
        from pipeline.snapshots import (
            export_step1_snapshot,
            export_step2_snapshot,
            export_reproduce_content,
        )
        os.makedirs("data/snapshots", exist_ok=True)
        export_step1_snapshot(raw_data, "data/snapshots/step1_raw.json")
        export_step2_snapshot(all_records, "data/snapshots/step2_normalized.json")
        export_reproduce_content("data/snapshots/reproduce.json")
        click.echo("  Snapshots written to data/snapshots/")

    # --- Step 6 (optional): Push ---
    if not skip_push:
        click.echo("Step 6: Pushing to Supabase...")
        from pipeline.push import (
            format_facility_for_supabase,
            format_provider_for_supabase,
            push_to_supabase,
            push_affiliations as _push_affiliations,
            push_state_status as _push_state_status,
        )

        all_rows = conn.execute("SELECT * FROM entity_scores").fetchall()
        facilities_out = []
        providers_out = []
        for row in all_rows:
            r = dict(row)
            r["domain_scores"] = json.loads(r["domain_scores"])
            domain_scores = {
                d: DomainScore(
                    domain=d,
                    score=v.get("score", 0.0),
                    coverage_pct=v.get("coverage_pct", 0.0),
                    guideline_count=v.get("guideline_count", 0),
                    t1_count=v.get("t1", 0),
                    t2_count=v.get("t2", 0),
                    t3_count=v.get("t3", 0),
                )
                for d, v in r["domain_scores"].items()
            }

            class _Entity:
                pass

            e = _Entity()
            e.entity_id = r["entity_id"]
            e.entity_type = r["entity_type"]
            e.entity_name = r["entity_name"]
            e.composite_score = r["composite_score"]
            e.domain_scores = domain_scores
            e.coverage_pct = r["coverage_pct"]
            e.score_basis = r["score_basis"]

            if r["entity_type"] == "facility":
                facilities_out.append(format_facility_for_supabase(e, state=state))
            else:
                providers_out.append(format_provider_for_supabase(e, state=state))

        push_to_supabase(facilities_out, providers_out)
        _push_affiliations(affiliations)
        click.echo(f"  Pushed {len(facilities_out)} facilities and {len(providers_out)} providers")

    conn.close()
    click.echo("Pipeline complete!")


# ---------------------------------------------------------------------------
# query
# ---------------------------------------------------------------------------


@cli.command()
@click.argument("term")
@click.option("--db-path", default=DEFAULT_DB_PATH, show_default=True, help="SQLite DB path")
def query(term, db_path):
    """Look up an entity by ID or name and print its scorecard."""
    conn = init_db(db_path)

    # Try exact ID first
    result = get_entity_score(conn, term)

    # If not found, search by name (case-insensitive)
    if result is None:
        rows = conn.execute(
            "SELECT * FROM entity_scores WHERE LOWER(entity_name) LIKE ?",
            (f"%{term.lower()}%",),
        ).fetchall()
        if rows:
            result = dict(rows[0])
            result["domain_scores"] = json.loads(result["domain_scores"])

    # Check for utilization scores
    util_result = None
    try:
        from pipeline.db import get_utilization_score
        util_result = get_utilization_score(conn, term)
        if util_result is None:
            util_rows = conn.execute(
                "SELECT * FROM utilization_scores WHERE LOWER(provider_name) LIKE ?",
                (f"%{term.lower()}%",),
            ).fetchall()
            if util_rows:
                util_result = dict(util_rows[0])
    except Exception:
        pass

    if result is None and util_result is None:
        conn.close()
        click.echo(f"No entity found matching '{term}'")
        sys.exit(1)

    conn.close()

    # Print ACOG scores if available
    if result is not None:
        entity_name = result["entity_name"]
        entity_type = result["entity_type"]
        entity_id = result["entity_id"]
        composite = result["composite_score"]
        coverage = result["coverage_pct"]
        domain_scores = result["domain_scores"]

        composite_str = f"{composite}/100" if composite is not None else "N/A"
        click.echo(f"\n{entity_name} ({entity_type.upper()}: {entity_id})")
        click.echo("=" * 50)
        click.echo(f"ACOG Composite Score: {composite_str}  (Coverage: {coverage}%)\n")

        for domain, ds in sorted(domain_scores.items()):
            score = ds.get("score", 0.0)
            cov = ds.get("coverage_pct", 0.0)
            gc = ds.get("guideline_count", 0)
            t1 = ds.get("t1", 0)
            t2 = ds.get("t2", 0)
            t3 = ds.get("t3", 0)
            domain_label = domain.replace("_", " ").title()
            click.echo(
                f"  {domain_label:<22} {score}/100  ({gc} guidelines, {t1} T1, {t2} T2, {t3} T3)"
            )
    elif util_result:
        # Provider found only in utilization_scores (no ACOG data)
        click.echo(f"\n{util_result['provider_name']} (PROVIDER: {util_result['npi']})")
        click.echo("=" * 50)
        click.echo(f"ACOG Composite Score: N/A (no facility affiliation)\n")

    if util_result:
        click.echo(f"\nUtilization Scores:")
        click.echo(f"  Overall Composite:   {util_result.get('overall_composite') or 'N/A'}/100")
        click.echo(f"  Peer Comparison:     {util_result.get('peer_comparison_score') or 'N/A'}/100")
        click.echo(f"  Volume Adequacy:     {util_result.get('volume_adequacy_score') or 'N/A'}/100")
        click.echo(f"  Payer Diversity:     {util_result.get('payer_diversity_score') or 'N/A'}/100")
        click.echo(f"  Billing Quality:     {util_result.get('billing_quality_score') or 'N/A'}/100")


# ---------------------------------------------------------------------------
# export
# ---------------------------------------------------------------------------


@cli.command()
@click.argument("term")
@click.option("--format", "fmt", type=click.Choice(["json", "csv"]), default="json", show_default=True)
@click.option("--db-path", default=DEFAULT_DB_PATH, show_default=True, help="SQLite DB path")
def export(term, fmt, db_path):
    """Export an entity scorecard as JSON or CSV."""
    conn = init_db(db_path)

    result = get_entity_score(conn, term)

    if result is None:
        rows = conn.execute(
            "SELECT * FROM entity_scores WHERE LOWER(entity_name) LIKE ?",
            (f"%{term.lower()}%",),
        ).fetchall()
        if rows:
            result = dict(rows[0])
            result["domain_scores"] = json.loads(result["domain_scores"])

    conn.close()

    if result is None:
        click.echo(f"No entity found matching '{term}'")
        sys.exit(1)

    if fmt == "json":
        click.echo(json.dumps(result, indent=2))
    else:
        # CSV: one row per domain
        output = io.StringIO()
        writer = csv.DictWriter(
            output,
            fieldnames=["entity_id", "entity_name", "domain", "score", "coverage_pct", "t1", "t2", "t3"],
        )
        writer.writeheader()
        for domain, ds in sorted(result["domain_scores"].items()):
            writer.writerow(
                {
                    "entity_id": result["entity_id"],
                    "entity_name": result["entity_name"],
                    "domain": domain,
                    "score": ds.get("score", 0.0),
                    "coverage_pct": ds.get("coverage_pct", 0.0),
                    "t1": ds.get("t1", 0),
                    "t2": ds.get("t2", 0),
                    "t3": ds.get("t3", 0),
                }
            )
        click.echo(output.getvalue(), nl=False)


# ---------------------------------------------------------------------------
# add-state
# ---------------------------------------------------------------------------


@cli.command("add-state")
@click.argument("state_code")
def add_state(state_code):
    """Scaffold a new state adapter folder."""
    import os

    code = state_code.strip().upper()
    code_lower = code.lower()
    base_dir = os.path.join(os.path.dirname(__file__), "pipeline", "states", code_lower)

    if os.path.exists(base_dir):
        click.echo(f"State adapter folder already exists: {base_dir}")
        return

    os.makedirs(base_dir, exist_ok=True)

    # __init__.py
    init_content = f'''"""
{code} state adapter.

Auto-generated scaffold. Implement the methods in this module.
"""

from pipeline.states.base import BaseStateAdapter
from pipeline.states.{code_lower}.birth_report import {code}BirthReportParser
from pipeline.states.{code_lower}.medicaid import {code}MedicaidParser


class {code}Adapter(BaseStateAdapter):
    """State adapter for {code}."""

    state_code = "{code}"
    state_name = "{code}"  # TODO: replace with full state name

    def __init__(self, birth_report_path=None, medicaid_path=None):
        self._birth_parser = {code}BirthReportParser(birth_report_path)
        self._medicaid_parser = {code}MedicaidParser(medicaid_path)

    def parse_birth_report(self):
        return self._birth_parser.parse()

    def parse_medicaid_data(self):
        return self._medicaid_parser.parse()

    def get_state_config(self):
        import os, yaml
        config_path = os.path.join(os.path.dirname(__file__), "config.yaml")
        with open(config_path, "r", encoding="utf-8") as fh:
            return yaml.safe_load(fh)

    def get_facility_crosswalk(self):
        return {{}}


def get_adapter() -> {code}Adapter:
    return {code}Adapter()
'''

    # config.yaml
    config_content = f"""state_code: {code}
state_name: {code}  # TODO: replace with full state name
data_sources:
  birth_report:
    url: ""
    description: "State birth report data"
  medicaid:
    url: ""
    description: "State Medicaid/CHIP data"
"""

    # birth_report.py
    birth_content = f'''"""
{code} birth report parser — scaffold.
Replace with real parsing logic.
"""


class {code}BirthReportParser:
    def __init__(self, path=None):
        self.path = path

    def parse(self) -> list[dict]:
        """Return raw birth report records. TODO: implement."""
        return []
'''

    # medicaid.py
    medicaid_content = f'''"""
{code} Medicaid parser — scaffold.
Replace with real parsing logic.
"""


class {code}MedicaidParser:
    def __init__(self, path=None):
        self.path = path

    def parse(self) -> list[dict]:
        """Return raw Medicaid records. TODO: implement."""
        return []
'''

    files = {
        "__init__.py": init_content,
        "config.yaml": config_content,
        "birth_report.py": birth_content,
        "medicaid.py": medicaid_content,
    }

    for filename, content in files.items():
        filepath = os.path.join(base_dir, filename)
        with open(filepath, "w", encoding="utf-8") as fh:
            fh.write(content)
        click.echo(f"  Created: {filepath}")

    click.echo(f"State adapter scaffold created for {code} at {base_dir}")
    click.echo(f"Next steps:")
    click.echo(f"  1. Edit pipeline/states/{code_lower}/config.yaml — set state_name and data URLs")
    click.echo(f"  2. Implement pipeline/states/{code_lower}/birth_report.py")
    click.echo(f"  3. Implement pipeline/states/{code_lower}/medicaid.py")
    click.echo(f"  4. Run: python cli.py run --state {code} --skip-push")


# ---------------------------------------------------------------------------
# state-status
# ---------------------------------------------------------------------------


@cli.command("state-status")
@click.option("--db-path", default=DEFAULT_DB_PATH, show_default=True, help="SQLite DB path")
def state_status(db_path):
    """Show status of all state adapters."""
    import os
    from pipeline.states import list_active_states, get_state_adapter

    active = list_active_states()
    if not active:
        click.echo("No state adapters registered.")
        return

    click.echo(f"\n{'STATE':<8} {'NAME':<30} {'STATUS':<12} {'FACILITIES':>12} {'PROVIDERS':>12}")
    click.echo("-" * 78)

    # Try to load DB counts if available
    db_counts: dict[str, dict] = {}
    try:
        db_dir = os.path.dirname(db_path)
        if (not db_dir or os.path.exists(db_dir)) and os.path.exists(db_path):
            conn = init_db(db_path)
            rows = conn.execute("SELECT * FROM state_adapters").fetchall()
            for row in rows:
                r = dict(row)
                db_counts[r["state_code"]] = r
            conn.close()
    except Exception:
        pass

    for code in active:
        try:
            adapter = get_state_adapter(code)
            name = adapter.state_name
        except Exception:
            name = code

        db_row = db_counts.get(code, {})
        status = db_row.get("adapter_status", "registered")
        fac_count = db_row.get("facility_count", "-")
        prov_count = db_row.get("provider_count", "-")

        click.echo(f"{code:<8} {name:<30} {status:<12} {str(fac_count):>12} {str(prov_count):>12}")

    click.echo()


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    cli()
