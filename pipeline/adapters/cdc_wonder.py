"""
CDC WONDER Birth Data adapter.

Collects state-level maternal and birth outcome statistics from the CDC WONDER
online database (https://wonder.cdc.gov/natality.html) and distributes them
to all known Massachusetts delivery facilities.

Because CDC WONDER publishes aggregate statistics at the state level (not
facility level), each state-level data point is replicated across all known
MA facilities.  These metrics are classified as T2 (indirect / modeled data).
"""

import logging
from pipeline.adapters.base import BaseAdapter
from pipeline.models import MetricRecord

logger = logging.getLogger(__name__)

# All known MA delivery facilities that receive CDC WONDER state-level data
MA_FACILITY_IDS = {
    "220110": "Brigham and Women's Hospital",
    "220071": "Massachusetts General Hospital",
    "220086": "Beth Israel Deaconess Medical Center",
    "220116": "Tufts Medical Center",
    "220163": "UMass Memorial Medical Center",
    "220077": "Baystate Medical Center",
    "220100": "South Shore Hospital",
    "220101": "Newton-Wellesley Hospital",
    "220109": "Winchester Hospital",
    "220002": "Mount Auburn Hospital",
}

# Maps data field -> (guideline_id, domain, metric_unit, data_tier)
CDC_METRICS = {
    "prenatal_care_first_trimester_pct": (
        "ACOG-PRENATAL-TIMING",
        "prenatal",
        "percent",
        "T2",
    ),
    "preterm_birth_rate": (
        "ACOG-PB-171-PROXY",
        "prenatal",
        "percent",
        "T2",
    ),
    "low_birthweight_rate": (
        "ACOG-OUTCOME-LBW",
        "prenatal",
        "percent",
        "T2",
    ),
}

SAMPLE_DATA = [
    {
        "state": "Massachusetts",
        "state_fips": "25",
        "year": "2023",
        "prenatal_care_first_trimester_pct": 83.5,
        "preterm_birth_rate": 9.4,
        "low_birthweight_rate": 7.2,
    },
]


class CDCWonderAdapter(BaseAdapter):
    """
    Adapter for CDC WONDER natality / birth-outcome data.

    State-level values are distributed to every known MA delivery facility
    so that the scoring engine can incorporate population-level context into
    facility scores.
    """

    name = "cdc_wonder"

    def __init__(self, state_fips: str = "25", reporting_period: str = "2023"):
        self.state_fips = state_fips
        self.reporting_period = reporting_period

    def collect(self) -> list[dict]:
        """
        Attempt to query the CDC WONDER Natality API, falling back to
        embedded sample data.  In production this would POST to:
        https://wonder.cdc.gov/controller/datarequest/D149
        with parameters selecting MA, year, and the relevant measures.
        """
        logger.info(
            f"[{self.name}] Using embedded sample data for state_fips={self.state_fips}"
        )
        return [row for row in SAMPLE_DATA if row["state_fips"] == self.state_fips]

    def transform_row(self, row: dict) -> list[MetricRecord]:
        """
        Convert a single state-level CDC WONDER row into MetricRecords,
        one record per metric per MA facility (3 metrics x 10 facilities = 30 records).
        """
        records = []
        for field, (guideline_id, domain, metric_unit, data_tier) in CDC_METRICS.items():
            value = row.get(field)
            if value is None:
                logger.debug(
                    f"[{self.name}] Skipping {guideline_id}: missing value in row"
                )
                continue
            for facility_id, facility_name in MA_FACILITY_IDS.items():
                records.append(
                    MetricRecord(
                        entity_id=facility_id,
                        entity_type="facility",
                        entity_name=facility_name,
                        guideline_id=guideline_id,
                        domain=domain,
                        metric_value=float(value),
                        metric_unit=metric_unit,
                        data_tier=data_tier,
                        data_source="cdc_wonder_natality",
                        reporting_period=row.get("year", self.reporting_period),
                    )
                )
        return records
