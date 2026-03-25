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
    insert_entity_score,
    insert_metric_records,
)
from pipeline.models import DomainScore, EntityScore
from pipeline.scoring import (
    apply_tier_multiplier,
    compute_composite_score,
    compute_domain_score,
    compute_raw_score,
)
from pipeline.transform import load_guidelines_catalog, run_transform

logging.basicConfig(level=logging.WARNING, format="%(levelname)s: %(message)s")
logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

DOMAIN_WEIGHTS = {
    "labor_delivery": 0.25,
    "prenatal": 0.20,
    "maternal_safety": 0.20,
    "postpartum": 0.15,
    "gynecologic": 0.10,
    "equity_mental_health": 0.10,
}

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
def run(db_path, skip_push, export_snapshots, real_data):
    """Full pipeline: collect → transform → score → (export) → (push)."""
    import os
    from pipeline.adapters.leapfrog import LeapfrogAdapter
    from pipeline.adapters.cms import CMSAdapter
    from pipeline.adapters.cdc_wonder import CDCWonderAdapter
    from pipeline.adapters.nppes import NPPESAdapter

    # Ensure DB directory exists
    db_dir = os.path.dirname(db_path)
    if db_dir:
        os.makedirs(db_dir, exist_ok=True)

    conn = init_db(db_path)

    # --- Step 1: Collect ---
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

    nppes = NPPESAdapter()
    providers = nppes.collect()

    # --- Step 2: Transform ---
    click.echo("Step 2: Transforming data...")
    all_records = run_transform(facility_records, providers)
    insert_metric_records(conn, all_records)
    click.echo(f"  {len(all_records)} total metric records inserted")

    # --- Step 3: Score ---
    click.echo("Step 3: Scoring entities...")
    count = score_all_entities(conn)
    click.echo(f"  {count} entities scored")

    # --- Step 4 (optional): Export snapshots ---
    if export_snapshots:
        click.echo("Step 4: Exporting snapshots...")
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

    # --- Step 5 (optional): Push ---
    if not skip_push:
        click.echo("Step 5: Pushing to Supabase...")
        from pipeline.push import format_facility_for_supabase, format_provider_for_supabase, push_to_supabase

        all_rows = conn.execute("SELECT * FROM entity_scores").fetchall()
        facilities = []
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
                facilities.append(format_facility_for_supabase(e))
            else:
                providers_out.append(format_provider_for_supabase(e))

        push_to_supabase(facilities, providers_out)
        click.echo(f"  Pushed {len(facilities)} facilities and {len(providers_out)} providers")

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

    conn.close()

    if result is None:
        click.echo(f"No entity found matching '{term}'")
        sys.exit(1)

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
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    cli()
