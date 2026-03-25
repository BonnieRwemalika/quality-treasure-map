"""
Abstract base class for state-specific data adapters.

Each state adapter knows how to:
  1. Parse that state's birth/vital statistics report
  2. Parse that state's Medicaid/HEDIS data
  3. Provide state configuration and facility crosswalks

The concrete ``run()`` method combines both sources and returns a flat list
of MetricRecord-compatible dicts (matching the raw_data_sources schema).
"""

import logging
from abc import ABC, abstractmethod

logger = logging.getLogger(__name__)


class BaseStateAdapter(ABC):
    """Abstract base for state data adapters."""

    # Subclasses MUST declare these as class-level attributes.
    state_code: str = ""   # e.g. "MA"
    state_name: str = ""   # e.g. "Massachusetts"

    # ------------------------------------------------------------------
    # Abstract interface
    # ------------------------------------------------------------------

    @abstractmethod
    def parse_birth_report(self) -> list[dict]:
        """
        Parse the state's birth / vital statistics report.

        Returns a list of raw metric dicts compatible with the
        raw_data_sources Supabase table schema.
        """
        ...

    @abstractmethod
    def parse_medicaid_data(self) -> list[dict]:
        """
        Parse the state's Medicaid / HEDIS quality data.

        Returns a list of raw metric dicts.  It is acceptable to return
        an empty list when the data is not machine-extractable.
        """
        ...

    @abstractmethod
    def get_state_config(self) -> dict:
        """
        Return state-level configuration (loaded from config.yaml or
        equivalent).  At minimum includes ``state_code`` and
        ``state_name``.
        """
        ...

    @abstractmethod
    def get_facility_crosswalk(self) -> dict:
        """
        Return a mapping of state-specific facility names to CMS CCN
        identifiers (or another canonical ID).

        Example::

            {"Brigham And Women's Hospital": "220110", ...}
        """
        ...

    # ------------------------------------------------------------------
    # Concrete run() — combines both data sources
    # ------------------------------------------------------------------

    def run(self) -> list[dict]:
        """
        Execute both parsers, merge results, and return combined records.

        Errors in either parser are caught and logged; the other source
        still contributes its records.
        """
        records: list[dict] = []

        try:
            birth_records = self.parse_birth_report()
            logger.info(
                "[%s] parse_birth_report() returned %d records",
                self.state_code,
                len(birth_records),
            )
            records.extend(birth_records)
        except Exception as exc:
            logger.error(
                "[%s] parse_birth_report() failed: %s", self.state_code, exc
            )

        try:
            medicaid_records = self.parse_medicaid_data()
            logger.info(
                "[%s] parse_medicaid_data() returned %d records",
                self.state_code,
                len(medicaid_records),
            )
            records.extend(medicaid_records)
        except Exception as exc:
            logger.error(
                "[%s] parse_medicaid_data() failed: %s", self.state_code, exc
            )

        logger.info(
            "[%s] run() total: %d records", self.state_code, len(records)
        )
        return records
