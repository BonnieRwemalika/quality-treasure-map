"""
Real data adapter that maps MA DPH Birth Report data to ACOG guideline metrics.

Replaces sample data from the original LeapfrogAdapter and CDCWonderAdapter with
facility-level data parsed from the MA DPH Birth Report 2022 PDF.

Mapping:
    dph_primary_cesarean_rate     -> ACOG-OCC-1  (NTSV C-section proxy)
    dph_vbac_rate                 -> ACOG-PB-205 (VBAC attempt rate)
    dph_low_birthweight_rate      -> ACOG-OUTCOME-LBW
    dph_adequate_prenatal_care_rate -> ACOG-PRENATAL-TIMING
    dph_preterm_rate              -> ACOG-PB-171-PROXY
"""

import logging
import os
from pipeline.adapters.base import BaseAdapter
from pipeline.adapters.real_data import parse_dph_birth_report
from pipeline.models import MetricRecord

logger = logging.getLogger(__name__)

DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "data", "sources")

# Maps DPH measure_id -> (guideline_id, domain, metric_unit, data_tier)
DPH_TO_GUIDELINE = {
    "dph_primary_cesarean_rate": (
        "ACOG-OCC-1",
        "labor_delivery",
        "percent",
        "T1",
    ),
    "dph_vbac_rate": (
        "ACOG-PB-205",
        "labor_delivery",
        "percent",
        "T1",
    ),
    "dph_low_birthweight_rate": (
        "ACOG-OUTCOME-LBW",
        "prenatal",
        "percent",
        "T2",
    ),
    "dph_adequate_prenatal_care_rate": (
        "ACOG-PRENATAL-TIMING",
        "prenatal",
        "percent",
        "T2",
    ),
    "dph_preterm_rate": (
        "ACOG-PB-171-PROXY",
        "prenatal",
        "percent",
        "T2",
    ),
}

# Crosswalk from DPH facility names to CMS CCN IDs
# Built from CMS Hospital Info + manual matching
DPH_TO_CCN = {
    "Anna Jaques Hospital": "220029",
    "Baystate Franklin Medical Center": "220016",
    "Baystate Medical Center": "220077",
    "Berkshire Medical Center": "220024",
    "Beth Israel Deaconess Hospital - Plymouth": "220060",
    "Beth Israel Deaconess Medical Center": "220086",
    "Beverly Hospital": "220033",
    "Boston Medical Center": "220031",
    "Brigham And Women's Hospital": "220110",
    "Brockton Hospital": "220052",
    "Cambridge Hospital": "220011",
    "Cape Cod Hospital": "220012",
    "Charlton Memorial Hospital": "220074",
    "Cooley Dickinson Hospital": "220015",
    "Emerson Hospital": "220084",
    "Fairview Hospital": "220017",
    "Good Samaritan Medical Center": "220111",
    "HealthAlliance - Clinton Hospital, Leominster": "220001",
    "Heywood Hospital": "220050",
    "Lawrence General Hospital": "220010",
    "Lowell General Hospital": "220063",
    "Martha's Vineyard Hospital": "220049",
    "Massachusetts General Hospital": "220071",
    "Melrose-Wakefield Hospital": "220070",
    "Mercy Medical Center": "220066",
    "Metrowest Med Ctr - Framingham Union Hospital": "220176",
    "Milford Regional Medical Center": "220090",
    "Mt. Auburn Hospital": "220002",
    "Nantucket Cottage Hospital": "220177",
    "Newton-Wellesley Hospital": "220101",
    "North Shore Medical Center - Salem Hospital": "220035",
    "Saint Vincent Hospital": "220176",
    "South Shore Hospital": "220100",
    "St. Elizabeth's Medical Center": "220036",
    "St. Lukes Hospital": "220013",
    "Steward Holy Family Hospital": "220036",
    "Sturdy Memorial Hospital": "220082",
    "Tufts Medical Center": "220116",
    "UMass Memorial Medical Ctr - Memorial Campus": "220163",
    "Winchester Hospital": "220109",
}


class RealDPHAdapter(BaseAdapter):
    """
    Adapter that uses real MA DPH Birth Report data for facility-level
    obstetric quality metrics.
    """

    name = "dph_birth_report"

    def __init__(self, reporting_period: str = "2022"):
        self.reporting_period = reporting_period
        self._pdf_path = os.path.join(DATA_DIR, "ma_dph_birth_report_2022.pdf")

    def collect(self) -> list[dict]:
        """Parse DPH Birth Report PDF for facility-level measures."""
        if not os.path.exists(self._pdf_path):
            logger.warning(f"[{self.name}] PDF not found: {self._pdf_path}")
            return []
        return parse_dph_birth_report(self._pdf_path)

    def transform_row(self, row: dict) -> list[MetricRecord]:
        """Convert a DPH parsed record into a MetricRecord if it maps to a guideline."""
        measure_id = row.get("measure_id", "")
        if measure_id not in DPH_TO_GUIDELINE:
            return []

        value = row.get("measure_value")
        if value is None:
            return []

        guideline_id, domain, metric_unit, data_tier = DPH_TO_GUIDELINE[measure_id]
        facility_name = row.get("entity_name", "")

        # Try to resolve CCN
        ccn = None
        for dph_name, ccn_id in DPH_TO_CCN.items():
            if _fuzzy_match(facility_name, dph_name):
                ccn = ccn_id
                break

        entity_id = ccn if ccn else facility_name

        return [
            MetricRecord(
                entity_id=entity_id,
                entity_type="facility",
                entity_name=facility_name,
                guideline_id=guideline_id,
                domain=domain,
                metric_value=float(value),
                metric_unit=metric_unit,
                data_tier=data_tier,
                data_source="ma_dph_birth_report_2022",
                reporting_period=self.reporting_period,
            )
        ]


def _fuzzy_match(name1: str, name2: str) -> bool:
    """Simple fuzzy matching for facility names."""
    n1 = name1.lower().replace("'", "'").replace("\u2019", "'").strip()
    n2 = name2.lower().replace("'", "'").replace("\u2019", "'").strip()
    # Exact match after normalization
    if n1 == n2:
        return True
    # One contains the other
    if n1 in n2 or n2 in n1:
        return True
    return False
