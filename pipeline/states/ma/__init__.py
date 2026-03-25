"""
Massachusetts state adapter.

Implements BaseStateAdapter for Massachusetts, combining:
  * MA DPH Annual Birth Report 2022 (Tables 13 and 20)
  * MassHealth EQR 2024 (placeholder — returns empty list)

Usage
-----
Via the state registry::

    from pipeline.states import get_state_adapter
    adapter = get_state_adapter("MA")
    records = adapter.run()

Or directly::

    from pipeline.states.ma import MassachusettsAdapter
    adapter = MassachusettsAdapter()
    records = adapter.run()
"""

import logging
import os
from typing import Optional

import yaml

from pipeline.states.base import BaseStateAdapter
from pipeline.states.ma.birth_report import MABirthReportParser
from pipeline.states.ma.medicaid import MAMedicaidParser

logger = logging.getLogger(__name__)

_CONFIG_PATH = os.path.join(os.path.dirname(__file__), "config.yaml")

# Crosswalk from DPH facility names -> CMS CCN identifiers
# Sourced from CMS Hospital Info + manual matching (mirrors real_leapfrog.py)
_DPH_TO_CCN: dict[str, str] = {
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


class MassachusettsAdapter(BaseStateAdapter):
    """
    State adapter for Massachusetts.

    Parses the MA DPH Annual Birth Report and the MassHealth EQR to produce
    raw metric records in the ``raw_data_sources`` schema.
    """

    state_code = "MA"
    state_name = "Massachusetts"

    def __init__(
        self,
        birth_report_path: Optional[str] = None,
        medicaid_path: Optional[str] = None,
    ) -> None:
        self._birth_parser = MABirthReportParser(birth_report_path)
        self._medicaid_parser = MAMedicaidParser(medicaid_path)

    # ------------------------------------------------------------------
    # BaseStateAdapter implementation
    # ------------------------------------------------------------------

    def parse_birth_report(self) -> list[dict]:
        """Parse Tables 13 and 20 from the MA DPH Birth Report PDF."""
        return self._birth_parser.parse()

    def parse_medicaid_data(self) -> list[dict]:
        """Return Medicaid records (currently empty — see MAMedicaidParser)."""
        return self._medicaid_parser.parse()

    def get_state_config(self) -> dict:
        """Load and return the MA state configuration from config.yaml."""
        with open(_CONFIG_PATH, "r", encoding="utf-8") as fh:
            return yaml.safe_load(fh)

    def get_facility_crosswalk(self) -> dict:
        """Return the DPH facility name -> CMS CCN crosswalk."""
        return dict(_DPH_TO_CCN)


# ---------------------------------------------------------------------------
# Module-level factory — required by the state registry
# ---------------------------------------------------------------------------

def get_adapter() -> MassachusettsAdapter:
    """Return a MassachusettsAdapter instance for the state registry."""
    return MassachusettsAdapter()
