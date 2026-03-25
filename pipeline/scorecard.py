"""Build flat provider scorecard records for Supabase."""
import json
import logging
import os
import sqlite3
from dotenv import load_dotenv

logger = logging.getLogger(__name__)
load_dotenv()

# Map guideline_id → scorecard column prefix
GUIDELINE_COLUMNS = {
    "ACOG-OCC-1": "ntsv_csection",
    "ACOG-PB-205": "vbac_rate",
    "ACOG-PB-198-EPIS": "episiotomy",
    "ACOG-PRENATAL-TIMING": "prenatal_timing",
    "ACOG-PB-171-PROXY": "preterm_birth",
    "ACOG-OUTCOME-LBW": "low_birthweight",
    "CMS-PC-07": "severe_morbidity",
    "TJC-PC-06": "newborn_complications",
    "TJC-PC-05": "breastfeeding",
}


def build_scorecard_from_db(db_path: str) -> list[dict]:
    """Build flat scorecard records from SQLite scored data."""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row

    # Get all providers with scores
    providers = conn.execute(
        "SELECT * FROM entity_scores WHERE entity_type = 'provider'"
    ).fetchall()

    # Get all facilities with scores (for affiliation lookup)
    facilities = {}
    for row in conn.execute("SELECT * FROM entity_scores WHERE entity_type = 'facility'"):
        facilities[row["entity_id"]] = dict(row)

    # Get guideline scores for each entity
    guideline_scores = {}
    for row in conn.execute("SELECT * FROM guideline_scores"):
        key = row["entity_id"]
        guideline_scores.setdefault(key, []).append(dict(row))

    # Get affiliations
    affiliations = {}
    try:
        for row in conn.execute("SELECT * FROM provider_affiliations"):
            npi = row["provider_npi"]
            affiliations.setdefault(npi, []).append(dict(row))
    except Exception:
        pass  # Table may not exist in older DBs

    conn.close()

    scorecards = []
    for provider in providers:
        p = dict(provider)
        domain_scores = json.loads(p["domain_scores"]) if isinstance(p["domain_scores"], str) else p["domain_scores"]

        record = {
            "name_provider": p["entity_name"],
            "npi_provider": p["entity_id"],
            "state": "MA",
            "specialty": "OB/GYN",
            "score_basis": p["score_basis"],
            "overall_acog_score": p["composite_score"],
            "overall_coverage_pct": p.get("coverage_pct"),
        }

        # Domain scores
        for domain_key, col_prefix in [
            ("labor_delivery", "labor_delivery"),
            ("prenatal", "prenatal"),
            ("maternal_safety", "maternal_safety"),
            ("postpartum", "postpartum"),
            ("gynecologic", "gynecologic"),
            ("equity_mental_health", "equity_mental_health"),
        ]:
            ds = domain_scores.get(domain_key)
            record[f"{col_prefix}_score"] = ds["score"] if ds else None

        # Individual guideline scores
        p_guidelines = guideline_scores.get(p["entity_id"], [])
        for gs in p_guidelines:
            col_prefix = GUIDELINE_COLUMNS.get(gs["guideline_id"])
            if col_prefix:
                record[f"{col_prefix}_score"] = gs["adjusted_score"]
                record[f"{col_prefix}_value"] = gs["metric_value"]

        # Affiliated facilities
        p_affs = affiliations.get(p["entity_id"], [])
        aff_list = []
        primary_name = None
        primary_ccn = None
        max_weight = 0

        for aff in p_affs:
            fac = facilities.get(aff["facility_ccn"], {})
            fac_name = fac.get("entity_name", aff["facility_ccn"])
            fac_score = fac.get("composite_score")
            weight = aff.get("affiliation_weight", 1.0)
            aff_list.append({
                "name": fac_name,
                "ccn": aff["facility_ccn"],
                "weight": weight,
                "score": fac_score,
            })
            if weight > max_weight:
                max_weight = weight
                primary_name = fac_name
                primary_ccn = aff["facility_ccn"]

        # If no affiliations, try to find facility from guideline scores source
        if not primary_name and p_guidelines:
            # Use the facility whose scores were inherited
            for gs in p_guidelines:
                for fac_id, fac in facilities.items():
                    fac_gs = guideline_scores.get(fac_id, [])
                    if any(fg["guideline_id"] == gs["guideline_id"] and
                           abs(fg["metric_value"] - gs["metric_value"]) < 0.01 for fg in fac_gs):
                        primary_name = fac["entity_name"]
                        primary_ccn = fac_id
                        aff_list = [{"name": primary_name, "ccn": primary_ccn, "weight": 1.0,
                                     "score": fac.get("composite_score")}]
                        break
                if primary_name:
                    break

        record["primary_facility_name"] = primary_name
        record["primary_facility_ccn"] = primary_ccn
        record["affiliated_facilities"] = json.dumps(aff_list) if aff_list else "[]"

        scorecards.append(record)

    # Also build scorecards for facilities (they are also "providers" in the marketplace sense)
    for fac_id, fac in facilities.items():
        domain_scores = json.loads(fac["domain_scores"]) if isinstance(fac["domain_scores"], str) else fac["domain_scores"]

        record = {
            "name_provider": fac["entity_name"],
            "npi_provider": fac_id,  # Using CCN as ID for facilities
            "state": "MA",
            "specialty": "OB/GYN Facility",
            "score_basis": fac["score_basis"],
            "overall_acog_score": fac["composite_score"],
            "overall_coverage_pct": fac.get("coverage_pct"),
        }

        for domain_key, col_prefix in [
            ("labor_delivery", "labor_delivery"),
            ("prenatal", "prenatal"),
            ("maternal_safety", "maternal_safety"),
            ("postpartum", "postpartum"),
            ("gynecologic", "gynecologic"),
            ("equity_mental_health", "equity_mental_health"),
        ]:
            ds = domain_scores.get(domain_key)
            record[f"{col_prefix}_score"] = ds["score"] if ds else None

        f_guidelines = guideline_scores.get(fac_id, [])
        for gs in f_guidelines:
            col_prefix = GUIDELINE_COLUMNS.get(gs["guideline_id"])
            if col_prefix:
                record[f"{col_prefix}_score"] = gs["adjusted_score"]
                record[f"{col_prefix}_value"] = gs["metric_value"]

        record["primary_facility_name"] = fac["entity_name"]
        record["primary_facility_ccn"] = fac_id
        record["affiliated_facilities"] = "[]"

        scorecards.append(record)

    logger.info(f"Built {len(scorecards)} scorecard records")
    return scorecards


def push_scorecards(scorecards: list[dict]) -> None:
    """Push scorecard records to Supabase."""
    url = os.getenv("SUPABASE_URL")
    key = os.getenv("SUPABASE_KEY")
    if not url or not key:
        logger.error("SUPABASE_URL and SUPABASE_KEY required")
        return

    from supabase import create_client
    client = create_client(url, key)

    # Batch upsert
    for i in range(0, len(scorecards), 50):
        chunk = scorecards[i:i + 50]
        client.table("provider_scorecard").upsert(chunk).execute()

    logger.info(f"Pushed {len(scorecards)} scorecards to Supabase")
