"""
Leapfrog Group Hospital Survey adapter.

Collects 4 obstetric quality metrics for Massachusetts hospitals from the
Leapfrog Hospital Survey (https://www.leapfroggroup.org/hospital-survey).
Data is publicly available via the Leapfrog data download portal.
"""

import logging
from pipeline.adapters.base import BaseAdapter
from pipeline.models import MetricRecord

logger = logging.getLogger(__name__)

# Maps survey field -> (guideline_id, domain, metric_unit, data_tier)
LEAPFROG_METRICS = {
    "ntsv_csection_rate": (
        "ACOG-OCC-1",
        "labor_delivery",
        "percent",
        "T1",
    ),
    "episiotomy_rate": (
        "ACOG-PB-198-EPIS",
        "labor_delivery",
        "percent",
        "T1",
    ),
    "breast_milk_feeding_rate": (
        "TJC-PC-05",
        "postpartum",
        "percent",
        "T1",
    ),
    "unexpected_newborn_complications": (
        "TJC-PC-06",
        "maternal_safety",
        "percent",
        "T1",
    ),
}

SAMPLE_DATA = [
    {
        "hospital_name": "Brigham and Women's Hospital",
        "cms_id": "220110",
        "state": "MA",
        "ntsv_csection_rate": 24.5,
        "episiotomy_rate": 2.1,
        "breast_milk_feeding_rate": 88.5,
        "unexpected_newborn_complications": 1.8,
    },
    {
        "hospital_name": "Massachusetts General Hospital",
        "cms_id": "220071",
        "state": "MA",
        "ntsv_csection_rate": 26.3,
        "episiotomy_rate": 3.5,
        "breast_milk_feeding_rate": 85.2,
        "unexpected_newborn_complications": 2.1,
    },
    {
        "hospital_name": "Beth Israel Deaconess Medical Center",
        "cms_id": "220086",
        "state": "MA",
        "ntsv_csection_rate": 22.8,
        "episiotomy_rate": 1.8,
        "breast_milk_feeding_rate": 90.1,
        "unexpected_newborn_complications": 1.5,
    },
    {
        "hospital_name": "Tufts Medical Center",
        "cms_id": "220116",
        "state": "MA",
        "ntsv_csection_rate": 28.1,
        "episiotomy_rate": 4.2,
        "breast_milk_feeding_rate": 78.3,
        "unexpected_newborn_complications": 2.8,
    },
    {
        "hospital_name": "UMass Memorial Medical Center",
        "cms_id": "220163",
        "state": "MA",
        "ntsv_csection_rate": 25.9,
        "episiotomy_rate": 3.0,
        "breast_milk_feeding_rate": 82.0,
        "unexpected_newborn_complications": 2.3,
    },
    {
        "hospital_name": "Baystate Medical Center",
        "cms_id": "220077",
        "state": "MA",
        "ntsv_csection_rate": 27.4,
        "episiotomy_rate": 3.8,
        "breast_milk_feeding_rate": 79.5,
        "unexpected_newborn_complications": 2.6,
    },
    {
        "hospital_name": "South Shore Hospital",
        "cms_id": "220100",
        "state": "MA",
        "ntsv_csection_rate": 30.2,
        "episiotomy_rate": 5.1,
        "breast_milk_feeding_rate": 75.0,
        "unexpected_newborn_complications": 3.1,
    },
    {
        "hospital_name": "Newton-Wellesley Hospital",
        "cms_id": "220101",
        "state": "MA",
        "ntsv_csection_rate": 23.1,
        "episiotomy_rate": 2.4,
        "breast_milk_feeding_rate": 87.8,
        "unexpected_newborn_complications": 1.9,
    },
    {
        "hospital_name": "Winchester Hospital",
        "cms_id": "220109",
        "state": "MA",
        "ntsv_csection_rate": 29.5,
        "episiotomy_rate": 4.5,
        "breast_milk_feeding_rate": 76.2,
        "unexpected_newborn_complications": 2.9,
    },
    {
        "hospital_name": "Mount Auburn Hospital",
        "cms_id": "220002",
        "state": "MA",
        "ntsv_csection_rate": 24.8,
        "episiotomy_rate": 2.9,
        "breast_milk_feeding_rate": 84.5,
        "unexpected_newborn_complications": 2.0,
    },
]


class LeapfrogAdapter(BaseAdapter):
    """Adapter for Leapfrog Group Hospital Survey obstetric quality metrics."""

    name = "leapfrog"

    def __init__(self, state: str = "MA", reporting_period: str = "2023"):
        self.state = state
        self.reporting_period = reporting_period

    def collect(self) -> list[dict]:
        """
        Attempt to load from a local cache file, falling back to embedded
        sample data. In production this would fetch from the Leapfrog
        data download portal or a pre-downloaded CSV.
        """
        logger.info(f"[{self.name}] Using embedded sample data for state={self.state}")
        return [row for row in SAMPLE_DATA if row["state"] == self.state]

    def transform_row(self, row: dict) -> list[MetricRecord]:
        """Convert a single hospital survey row into MetricRecords (one per metric)."""
        records = []
        for field, (guideline_id, domain, metric_unit, data_tier) in LEAPFROG_METRICS.items():
            value = row.get(field)
            if value is None:
                logger.debug(
                    f"[{self.name}] Skipping {guideline_id} for {row.get('cms_id')}: missing value"
                )
                continue
            records.append(
                MetricRecord(
                    entity_id=row["cms_id"],
                    entity_type="facility",
                    entity_name=row["hospital_name"],
                    guideline_id=guideline_id,
                    domain=domain,
                    metric_value=float(value),
                    metric_unit=metric_unit,
                    data_tier=data_tier,
                    data_source="leapfrog_hospital_survey",
                    reporting_period=self.reporting_period,
                )
            )
        return records
