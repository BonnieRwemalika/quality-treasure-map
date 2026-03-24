import pytest
from pipeline.push import format_facility_for_supabase, format_provider_for_supabase
from pipeline.models import EntityScore, DomainScore

def test_format_facility_for_supabase():
    domain = DomainScore("labor_delivery", 82.0, 70.0, 7, 5, 1, 1)
    entity = EntityScore(entity_id="220110", entity_type="facility",
        entity_name="Brigham and Women's Hospital", composite_score=78.0,
        domain_scores={"labor_delivery": domain}, coverage_pct=62.0, score_basis="direct")
    result = format_facility_for_supabase(entity)
    assert result["ccn"] == "220110"
    assert result["composite_score"] == 78.0
    assert "labor_delivery" in result["domain_scores"]

def test_format_provider_for_supabase():
    domain = DomainScore("labor_delivery", 82.0, 70.0, 7, 5, 1, 1)
    entity = EntityScore(entity_id="1234567001", entity_type="provider",
        entity_name="Jane Smith, MD", composite_score=78.0,
        domain_scores={"labor_delivery": domain}, coverage_pct=62.0, score_basis="facility-derived")
    result = format_provider_for_supabase(entity, facility_npi="220110")
    assert result["npi"] == "1234567001"
    assert result["facility_npi"] == "220110"
    assert result["score_basis"] == "facility-derived"
