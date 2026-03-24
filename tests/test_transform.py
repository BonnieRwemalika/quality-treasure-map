import pytest
from pipeline.transform import load_guidelines_catalog, run_transform, link_providers_to_facilities
from pipeline.models import MetricRecord

def test_load_guidelines_catalog():
    catalog = load_guidelines_catalog()
    assert len(catalog) >= 40
    assert all(hasattr(g, "guideline_id") for g in catalog)
    domains = {g.domain for g in catalog}
    assert "labor_delivery" in domains
    assert "prenatal" in domains

def test_link_providers_to_facilities():
    providers = [
        {"npi": "111", "first_name": "Jane", "last_name": "Smith", "credential": "MD", "facility_cms_id": "220110"},
        {"npi": "222", "first_name": "Bob", "last_name": "Jones", "credential": "DO", "facility_cms_id": "220071"},
    ]
    facility_scores = {
        "220110": [MetricRecord("220110", "facility", "BWH", "ACOG-OCC-1", "labor_delivery",
                     25.0, "percent", "T1", "leapfrog", "2024", 23.9, "ACOG")],
    }
    provider_records = link_providers_to_facilities(providers, facility_scores)
    jane_records = [r for r in provider_records if r.entity_id == "111"]
    assert len(jane_records) == 1
    assert jane_records[0].entity_name == "Jane Smith, MD"
    assert jane_records[0].data_source == "leapfrog"

def test_run_transform():
    metric_records = [MetricRecord("220110", "facility", "BWH", "ACOG-OCC-1", "labor_delivery",
                     25.0, "percent", "T1", "leapfrog", "2024", 23.9, "ACOG")]
    providers = [{"npi": "111", "first_name": "Jane", "last_name": "Smith", "credential": "MD", "facility_cms_id": "220110"}]
    result = run_transform(metric_records, providers)
    facility_records = [r for r in result if r.entity_type == "facility"]
    provider_records = [r for r in result if r.entity_type == "provider"]
    assert len(facility_records) >= 1
    assert len(provider_records) >= 1
