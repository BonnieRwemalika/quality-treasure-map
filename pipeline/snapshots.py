import json
import logging
from dataclasses import asdict
from pipeline.models import MetricRecord

logger = logging.getLogger(__name__)

def export_step1_snapshot(raw_data, output_path):
    sources = []
    for source_name, rows in raw_data.items():
        sources.append({"name": source_name, "record_count": len(rows),
                        "sample_rows": rows[:20], "columns": list(rows[0].keys()) if rows else []})
    with open(output_path, "w") as f:
        json.dump({"sources": sources}, f, indent=2)

def export_step2_snapshot(records, output_path):
    data = {"metric_records": [asdict(r) for r in records],
            "entity_summary": _summarize_entities(records)}
    with open(output_path, "w") as f:
        json.dump(data, f, indent=2)

def _summarize_entities(records):
    facilities = set()
    providers = set()
    for r in records:
        if r.entity_type == "facility": facilities.add(r.entity_id)
        elif r.entity_type == "provider": providers.add(r.entity_id)
    return {"facility_count": len(facilities), "provider_count": len(providers)}

def export_reproduce_content(output_path):
    content = {
        "step1": {
            "why": "Raw data must be collected from public health data sources before scoring.",
            "sources": [
                {"name": "Leapfrog Group", "url": "https://www.leapfroggroup.org/compare-hospitals",
                 "access_method": "Public website", "update_frequency": "Annual",
                 "columns": {"hospital_name": "Hospital name", "cms_id": "CMS Certification Number",
                             "ntsv_csection_rate": "NTSV cesarean rate (%)", "episiotomy_rate": "Episiotomy rate (%)",
                             "breast_milk_feeding_rate": "Exclusive breast milk feeding (%)",
                             "unexpected_newborn_complications": "Unexpected newborn complications (per 1k)"}},
                {"name": "CMS Care Compare", "url": "https://www.medicare.gov/care-compare/",
                 "access_method": "CMS Data API", "update_frequency": "Quarterly",
                 "columns": {"facility_id": "CMS Certification Number", "facility_name": "Hospital name",
                             "measure_id": "Quality measure ID", "score": "Measure value"}},
                {"name": "CDC WONDER", "url": "https://wonder.cdc.gov/",
                 "access_method": "Form-based query", "update_frequency": "Annual",
                 "columns": {"state": "State name", "preterm_birth_rate": "Preterm births per 100",
                             "low_birthweight_rate": "Low birth weight per 100",
                             "prenatal_care_first_trimester_pct": "% first trimester prenatal care"}},
                {"name": "NPPES NPI Registry", "url": "https://npiregistry.cms.hhs.gov/",
                 "access_method": "REST API", "update_frequency": "Monthly",
                 "columns": {"npi": "National Provider Identifier", "first_name": "First name",
                             "last_name": "Last name", "taxonomy_code": "Specialty code",
                             "practice_address": "Practice location"}}],
            "reproduce_command": "python cli.py collect"},
        "step2": {
            "why": "Different sources use different formats. This step normalizes everything into a common entity/metric model.",
            "entity_resolution": "Providers linked to facilities via NPPES NPI data.",
            "column_mapping": {"entity_id": "NPI or CCN", "entity_type": "facility/practice/provider",
                               "guideline_id": "ACOG guideline reference", "domain": "Clinical domain",
                               "metric_value": "Measured value", "data_tier": "T1/T2/T3",
                               "data_source": "Source adapter"},
            "reproduce_command": "python cli.py transform"},
        "step3": {
            "why": "Normalized metrics are scored against ACOG benchmarks and rolled up.",
            "scoring_formulas": {
                "threshold_lower_is_better": "score = max(0, 100 - ((value - target) / (worst - target)) * 100)",
                "threshold_higher_is_better": "score = max(0, 100 - ((target - value) / (target - worst)) * 100)",
                "binary": "Yes = 100, No = 0", "percentile": "score = percentile_rank * 100"},
            "tier_multipliers": {"T1": 1.0, "T2": 0.75, "T3": 0.5},
            "domain_weights": {"labor_delivery": 0.25, "prenatal": 0.20, "maternal_safety": 0.20,
                               "postpartum": 0.15, "gynecologic": 0.10, "equity_mental_health": 0.10},
            "missing_data_rules": ["Domain needs >=2 T1/T2 guidelines",
                                   "Insufficient domain weight redistributed", "Composite needs >=3 scored domains"],
            "reproduce_command": "python cli.py score"}}
    with open(output_path, "w") as f:
        json.dump(content, f, indent=2)
