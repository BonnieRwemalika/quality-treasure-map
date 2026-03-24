import os
import json
import logging
from dotenv import load_dotenv
from pipeline.models import EntityScore, DomainScore

logger = logging.getLogger(__name__)
load_dotenv()

def format_facility_for_supabase(entity):
    return {"ccn": entity.entity_id, "npi": entity.entity_id, "name": entity.entity_name,
            "composite_score": entity.composite_score,
            "domain_scores": {d: ds.to_dict() for d, ds in entity.domain_scores.items()},
            "coverage_pct": entity.coverage_pct, "score_basis": entity.score_basis}

def format_provider_for_supabase(entity, facility_npi=None):
    return {"npi": entity.entity_id, "name": entity.entity_name, "specialty": "OB/GYN",
            "facility_npi": facility_npi, "practice_npi": None,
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
