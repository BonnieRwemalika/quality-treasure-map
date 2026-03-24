"""
Stub adapters for data sources not yet integrated.

Each stub class satisfies the BaseAdapter interface and is safe to include in
the pipeline run; it will simply produce no records until a full implementation
is provided.
"""

import logging
from pipeline.adapters.base import BaseAdapter
from pipeline.models import MetricRecord

logger = logging.getLogger(__name__)


class CHIAStubAdapter(BaseAdapter):
    """
    Stub for the Center for Health Information and Analysis (CHIA) data.

    When implemented, this adapter will collect facility-level payer-mix,
    parity compliance flags, and maternity-care utilization statistics from
    CHIA's public data releases:
    https://www.chiamass.gov/annual-report-on-the-performance-of-the-massachusetts-health-care-system/

    Expected schema (per row):
        facility_id: str         CMS provider ID
        facility_name: str
        parity_compliant: bool   Mental-health parity compliance indicator
        medicaid_pct: float      Percentage of Medicaid-covered deliveries
        reporting_year: int
    """

    name = "chia"

    def collect(self) -> list[dict]:
        logger.info(f"[{self.name}] Stub — no data collected")
        return []

    def transform_row(self, row: dict) -> list[MetricRecord]:
        return []


class HEDISStubAdapter(BaseAdapter):
    """
    Stub for HEDIS (Healthcare Effectiveness Data and Information Set) measures.

    When implemented, this adapter will ingest NCQA HEDIS measure files
    submitted by health plans operating in Massachusetts, extracting prenatal
    and postpartum care rates:
    - PPC: Prenatal and Postpartum Care
    - FUP: Follow-Up After Psychiatric Hospitalization

    Expected schema (per row):
        plan_id: str             NCQA plan ID
        measure_id: str          HEDIS measure identifier
        rate: float              Observed rate (0–100)
        denominator: int         Eligible population
        reporting_year: int
    """

    name = "hedis"

    def collect(self) -> list[dict]:
        logger.info(f"[{self.name}] Stub — no data collected")
        return []

    def transform_row(self, row: dict) -> list[MetricRecord]:
        return []


class MPQCStubAdapter(BaseAdapter):
    """
    Stub for Massachusetts Perinatal Quality Collaborative (MPQC) data.

    When implemented, this adapter will collect hospital-submitted perinatal
    quality improvement metrics from the MPQC collaborative registry,
    including:
    - OB hemorrhage bundle compliance rates
    - Hypertension in pregnancy treatment timeliness
    - Safe reduction of primary cesarean delivery rates

    Expected schema (per row):
        facility_id: str         CMS provider ID
        bundle_id: str           MPQC bundle/measure identifier
        compliance_rate: float   Bundle compliance rate (0–100)
        submission_quarter: str  e.g. "2023-Q4"
    """

    name = "mpqc"

    def collect(self) -> list[dict]:
        logger.info(f"[{self.name}] Stub — no data collected")
        return []

    def transform_row(self, row: dict) -> list[MetricRecord]:
        return []


class SelfAttestationStubAdapter(BaseAdapter):
    """
    Stub for provider / practice self-attestation data.

    When implemented, this adapter will read structured attestation submissions
    collected via the ACOG Quality portal (web form or CSV upload).  Providers
    attest to policies and practices that cannot be measured from claims or
    administrative data, such as:
    - Screening tool adoption (Edinburgh Postnatal Depression Scale, EPDS)
    - Doula/support person access policy
    - Antenatal corticosteroid administration protocol

    Expected schema (per row):
        provider_npi: str        Attesting provider NPI
        attestation_id: str      Internal attestation question ID
        attested: bool           True if the provider attests to the item
        attested_at: str         ISO-8601 timestamp of submission
    """

    name = "self_attestation"

    def collect(self) -> list[dict]:
        logger.info(f"[{self.name}] Stub — no data collected")
        return []

    def transform_row(self, row: dict) -> list[MetricRecord]:
        return []
