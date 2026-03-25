import os
import json
import logging
from dotenv import load_dotenv
from pipeline.models import EntityScore, DomainScore

logger = logging.getLogger(__name__)
load_dotenv()

def format_facility_for_supabase(entity, state="MA"):
    return {"ccn": entity.entity_id, "npi": entity.entity_id, "name": entity.entity_name,
            "state": state,
            "composite_score": entity.composite_score,
            "domain_scores": {d: ds.to_dict() for d, ds in entity.domain_scores.items()},
            "coverage_pct": entity.coverage_pct, "score_basis": entity.score_basis}

def format_provider_for_supabase(entity, state="MA"):
    return {"npi": entity.entity_id, "name": entity.entity_name, "specialty": "OB/GYN",
            "state": state,
            "composite_score": entity.composite_score,
            "domain_scores": {d: ds.to_dict() for d, ds in entity.domain_scores.items()},
            "score_basis": entity.score_basis, "coverage_pct": entity.coverage_pct}

def push_to_supabase(facilities, providers, guideline_scores=None, guidelines_catalog=None):
    url = os.getenv("SUPABASE_URL")
    key = os.getenv("SUPABASE_KEY")
    if not url or not key:
        logger.error("SUPABASE_URL and SUPABASE_KEY must be set in .env")
        return
    try:
        from supabase import create_client
        client = create_client(url, key)
        if guidelines_catalog:
            client.table("guidelines_catalog").upsert(guidelines_catalog).execute()
        if facilities:
            client.table("facilities").upsert(facilities).execute()
        if providers:
            client.table("providers").upsert(providers).execute()
        if guideline_scores:
            for i in range(0, len(guideline_scores), 100):
                client.table("guideline_scores").upsert(guideline_scores[i:i+100]).execute()
        logger.info("Supabase push complete")
    except Exception as e:
        logger.error(f"Supabase push failed: {e}")
        raise


def push_affiliations(affiliations: list[dict]) -> None:
    """Upsert provider affiliations to the Supabase provider_affiliations table."""
    url = os.getenv("SUPABASE_URL")
    key = os.getenv("SUPABASE_KEY")
    if not url or not key:
        logger.error("SUPABASE_URL and SUPABASE_KEY must be set in .env")
        return
    if not affiliations:
        return
    try:
        from supabase import create_client
        client = create_client(url, key)
        rows = [
            {
                "provider_npi": a["provider_npi"],
                "facility_ccn": a["facility_ccn"],
                "affiliation_weight": a.get("affiliation_weight", 1.0),
                "source": a.get("source", "unknown"),
                "confidence": a.get("confidence", 0.5),
            }
            for a in affiliations
        ]
        client.table("provider_affiliations").upsert(rows).execute()
        logger.info("Affiliations push complete (%d rows)", len(rows))
    except Exception as e:
        logger.error(f"Affiliations push failed: {e}")
        raise


def push_state_status(
    state_code: str,
    state_name: str,
    status: str,
    facility_count: int,
    provider_count: int,
) -> None:
    """Upsert a state adapter status row to the Supabase state_adapters table."""
    url = os.getenv("SUPABASE_URL")
    key = os.getenv("SUPABASE_KEY")
    if not url or not key:
        logger.error("SUPABASE_URL and SUPABASE_KEY must be set in .env")
        return
    try:
        from supabase import create_client
        client = create_client(url, key)
        client.table("state_adapters").upsert(
            {
                "state_code": state_code.upper(),
                "state_name": state_name,
                "adapter_status": status,
                "facility_count": facility_count,
                "provider_count": provider_count,
            }
        ).execute()
        logger.info("State status push complete for %s", state_code)
    except Exception as e:
        logger.error(f"State status push failed: {e}")
        raise
