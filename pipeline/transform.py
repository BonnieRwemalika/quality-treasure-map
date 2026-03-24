import json
import os
import logging
from pipeline.models import MetricRecord, GuidelineConfig

logger = logging.getLogger(__name__)
CATALOG_PATH = os.path.join(os.path.dirname(__file__), "config", "guidelines_catalog.json")

def load_guidelines_catalog(path: str = CATALOG_PATH) -> list[GuidelineConfig]:
    with open(path) as f:
        data = json.load(f)
    return [GuidelineConfig(**entry) for entry in data]

def link_providers_to_facilities(providers, facility_metrics):
    provider_records = []
    for provider in providers:
        facility_id = provider.get("facility_cms_id")
        if not facility_id or facility_id not in facility_metrics:
            continue
        name = f"{provider.get('first_name', '')} {provider.get('last_name', '')}".strip()
        credential = provider.get("credential", "")
        full_name = f"{name}, {credential}" if credential else name
        for facility_record in facility_metrics[facility_id]:
            provider_records.append(MetricRecord(
                entity_id=provider["npi"], entity_type="provider", entity_name=full_name,
                guideline_id=facility_record.guideline_id, domain=facility_record.domain,
                metric_value=facility_record.metric_value, metric_unit=facility_record.metric_unit,
                data_tier=facility_record.data_tier, data_source=facility_record.data_source,
                reporting_period=facility_record.reporting_period,
                benchmark_value=facility_record.benchmark_value, benchmark_source=facility_record.benchmark_source))
    logger.info(f"Linked {len(provider_records)} metric records to {len(providers)} providers")
    return provider_records

def run_transform(metric_records, providers):
    facility_metrics = {}
    for record in metric_records:
        if record.entity_type == "facility":
            facility_metrics.setdefault(record.entity_id, []).append(record)
    provider_records = link_providers_to_facilities(providers, facility_metrics)
    all_records = list(metric_records) + provider_records
    logger.info(f"Transform complete: {len(metric_records)} facility + {len(provider_records)} provider = {len(all_records)} total")
    return all_records
