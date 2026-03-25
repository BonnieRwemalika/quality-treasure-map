"""
MA Medicaid / MassHealth EQR parser.

Most HEDIS rates in the MassHealth EQR PDF are not reliably machine-extractable
at the facility level (they are reported at MCO/plan level, not hospital level).
This wrapper returns an empty list and serves as a placeholder for when
structured Medicaid data becomes available.
"""

import logging
import os
from typing import Optional

logger = logging.getLogger(__name__)


class MAMedicaidParser:
    """
    Wrapper for MassHealth EQR data.

    The current MassHealth EQR report presents HEDIS rates by managed-care
    organisation (MCO) rather than by individual facility, which makes
    facility-level extraction unreliable from the PDF alone.  This class
    returns an empty list as a documented placeholder.

    Parameters
    ----------
    pdf_path:
        Path to the MassHealth EQR PDF (optional; not used in the current
        implementation but accepted for interface consistency).
    """

    SOURCE_NAME = "masshealth_eqr"
    SOURCE_YEAR = "2024"

    def __init__(self, pdf_path: Optional[str] = None) -> None:
        if pdf_path is None:
            project_root = os.path.abspath(
                os.path.join(os.path.dirname(__file__), "..", "..", "..")
            )
            pdf_path = os.path.join(
                project_root, "data", "sources", "masshealth_eqr_2024.pdf"
            )
        self.pdf_path = pdf_path

    def parse(self) -> list[dict]:
        """
        Return an empty list.

        HEDIS rates in the MassHealth EQR are reported at MCO (plan) level,
        not at individual hospital level.  Facility-level extraction is not
        feasible from this PDF without additional crosswalk data.
        """
        logger.info(
            "[MA] MAMedicaidParser: HEDIS rates not extractable at facility "
            "level from EQR PDF — returning empty list"
        )
        return []
