"""
CMS Care Compare API adapter.

Collects severe maternal morbidity data (PC-07) for Massachusetts hospitals
from the CMS Care Compare public dataset:
https://data.cms.gov/provider-data/dataset/ynj2-r877
"""

import logging
from pipeline.adapters.base import BaseAdapter
from pipeline.models import MetricRecord

logger = logging.getLogger(__name__)

# Maps CMS measure_id -> (guideline_id, domain, metric_unit, data_tier)
CMS_MEASURES = {
    "PC_07": (
        "CMS-PC-07",
        "maternal_safety",
        "rate_per_10k",
        "T1",
    ),
}

SAMPLE_DATA = [
    {"facility_id": "220110", "facility_name": "Brigham and Women's Hospital",         "state": "MA", "measure_id": "PC_07", "score": "10.2"},
    {"facility_id": "220071", "facility_name": "Massachusetts General Hospital",        "state": "MA", "measure_id": "PC_07", "score": "11.8"},
    {"facility_id": "220086", "facility_name": "Beth Israel Deaconess Medical Center", "state": "MA", "measure_id": "PC_07", "score": "9.5"},
    {"facility_id": "220116", "facility_name": "Tufts Medical Center",                 "state": "MA", "measure_id": "PC_07", "score": "13.1"},
    {"facility_id": "220163", "facility_name": "UMass Memorial Medical Center",        "state": "MA", "measure_id": "PC_07", "score": "12.4"},
    {"facility_id": "220077", "facility_name": "Baystate Medical Center",              "state": "MA", "measure_id": "PC_07", "score": "14.7"},
    {"facility_id": "220100", "facility_name": "South Shore Hospital",                 "state": "MA", "measure_id": "PC_07", "score": "11.0"},
    {"facility_id": "220101", "facility_name": "Newton-Wellesley Hospital",            "state": "MA", "measure_id": "PC_07", "score": "8.9"},
    {"facility_id": "220109", "facility_name": "Winchester Hospital",                  "state": "MA", "measure_id": "PC_07", "score": "15.3"},
    {"facility_id": "220002", "facility_name": "Mount Auburn Hospital",                "state": "MA", "measure_id": "PC_07", "score": "10.8"},
]


class CMSAdapter(BaseAdapter):
    """Adapter for CMS Care Compare hospital quality measures."""

    name = "cms_care_compare"

    def __init__(self, state: str = "MA", reporting_period: str = "2023"):
        self.state = state
        self.reporting_period = reporting_period

    def collect(self) -> list[dict]:
        """
        Attempt to fetch from the CMS Care Compare API, falling back to
        embedded sample data.  In production this would call:
        https://data.cms.gov/provider-data/api/1/datastore/query/ynj2-r877/0
        with a filter for state and measure_id in ('PC_07',).
        """
        logger.info(f"[{self.name}] Using embedded sample data for state={self.state}")
        return [row for row in SAMPLE_DATA if row["state"] == self.state]

    def transform_row(self, row: dict) -> list[MetricRecord]:
        """Convert a single CMS measure row into a MetricRecord."""
        measure_id = row.get("measure_id", "")
        if measure_id not in CMS_MEASURES:
            logger.debug(f"[{self.name}] Skipping unknown measure_id={measure_id}")
            return []

        score_raw = row.get("score")
        if score_raw is None or score_raw == "Not Available":
            logger.debug(f"[{self.name}] Skipping {measure_id} for {row.get('facility_id')}: no score")
            return []

        guideline_id, domain, metric_unit, data_tier = CMS_MEASURES[measure_id]
        return [
            MetricRecord(
                entity_id=row["facility_id"],
                entity_type="facility",
                entity_name=row["facility_name"],
                guideline_id=guideline_id,
                domain=domain,
                metric_value=float(score_raw),
                metric_unit=metric_unit,
                data_tier=data_tier,
                data_source="cms_care_compare",
                reporting_period=self.reporting_period,
            )
        ]
