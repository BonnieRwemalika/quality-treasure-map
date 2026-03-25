"""
MA DPH Birth Report parser.

Parses Tables 13 and 20 from the Massachusetts DPH Annual Birth Report (2022).
This is a refactoring of the original parsing logic in
``pipeline/adapters/real_data.py`` into the state-adapter structure.

Tables
------
* Table 13 (page 30) — Birth Characteristics by Facility:
    low birthweight rate, adequate prenatal care rate, late preterm rate.

* Table 20 (page 46) — Cesarean Deliveries and VBACs by Facility:
    total cesarean rate, primary cesarean rate, VBAC rate.
"""

import logging
import os
import re
from typing import Optional

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Utility helpers  (mirrors real_data.py; kept local to avoid coupling)
# ---------------------------------------------------------------------------

def _clean_number(val: str) -> Optional[float]:
    """Parse a numeric string, returning None for suppressed or missing values."""
    if val is None:
        return None
    val = val.strip()
    if not val or val in ("--", "--4", "--8", "***", "N/A", "Not Available", ""):
        return None
    val = val.replace(",", "")
    try:
        return float(val)
    except ValueError:
        return None


def _clean_pct(val: str) -> Optional[float]:
    """Parse a percentage string (with or without '%' sign)."""
    if val is None:
        return None
    val = val.strip().replace("%", "")
    return _clean_number(val)


def _normalize_facility_name(name: str) -> str:
    """Normalize facility names for cross-source matching."""
    name = name.strip()
    name = name.replace("\u2019", "'").replace("\u2018", "'")
    name = name.replace("\u201c", '"').replace("\u201d", '"')
    return name


# ---------------------------------------------------------------------------
# Main parser class
# ---------------------------------------------------------------------------

class MABirthReportParser:
    """
    Parses the MA DPH Annual Birth Report PDF.

    Parameters
    ----------
    pdf_path:
        Absolute path to the PDF file.  Defaults to the project-relative
        path ``data/sources/ma_dph_birth_report_2022.pdf``.
    """

    SOURCE_NAME = "dph_birth_report"
    SOURCE_YEAR = "2022"

    # Page indices are 0-based
    TABLE13_PAGE = 29   # page 30
    TABLE20_PAGE = 45   # page 46

    def __init__(self, pdf_path: Optional[str] = None) -> None:
        if pdf_path is None:
            # Resolve relative to project root (two levels up from this file)
            project_root = os.path.abspath(
                os.path.join(os.path.dirname(__file__), "..", "..", "..")
            )
            pdf_path = os.path.join(
                project_root, "data", "sources", "ma_dph_birth_report_2022.pdf"
            )
        self.pdf_path = pdf_path

    # ------------------------------------------------------------------
    # Public entry point
    # ------------------------------------------------------------------

    def parse(self) -> list[dict]:
        """Parse both tables and return combined records."""
        records: list[dict] = []
        records.extend(self._parse_table20())
        records.extend(self._parse_table13())
        logger.info(
            "[MA] MABirthReportParser produced %d records total", len(records)
        )
        return records

    # ------------------------------------------------------------------
    # Table 20 — C-section / VBAC
    # ------------------------------------------------------------------

    def _parse_table20(self) -> list[dict]:
        """
        Parse Table 20: Cesarean Deliveries and VBACs.

        Columns: Deliveries, TotalCesN, TotalCes%, PrimCesN, PrimCes%,
                 RepeatCesN, RepeatCes%, VBACN, VBAC%
        """
        import pdfplumber

        records: list[dict] = []
        pdf = pdfplumber.open(self.pdf_path)

        page = pdf.pages[self.TABLE20_PAGE]
        text = page.extract_text()
        if not text:
            logger.warning("[MA] Could not extract text from Table 20 page")
            pdf.close()
            return records

        lines = text.split("\n")
        parsing = False

        for line in lines:
            line = line.strip()
            if not line:
                continue

            if line.startswith("State Total"):
                parsing = True
                continue

            if not parsing:
                continue

            # Stop at footnotes / source lines
            if line.startswith("1") and "births" in line.lower():
                break
            if line.startswith("Source:"):
                break

            # Try regex first
            match = re.match(
                r'^(.+?)\s+([\d,]+)\s+([\d,]+)\s+([\d.]+)\s+([\d,]+)\s+([\d.]+)'
                r'\s+([\d,]+)\s+([\d.]+)\s+(.+?)\s+([\d.]+)$',
                line,
            )
            if not match:
                match = re.match(
                    r'^(.+?)\s+([\d,]+)\s+([\d,]+)\s+([\d.]+)\s+([\d,]+)\s+([\d.]+)'
                    r'\s+([\d,]+)\s+([\d.]+)\s+(.+?)\s+(.+)$',
                    line,
                )

            if match:
                facility_name = match.group(1).strip()
                deliveries       = _clean_number(match.group(2))
                total_ces_n      = _clean_number(match.group(3))
                total_ces_pct    = _clean_pct(match.group(4))
                primary_ces_n    = _clean_number(match.group(5))
                primary_ces_pct  = _clean_pct(match.group(6))
                repeat_ces_n     = _clean_number(match.group(7))
                repeat_ces_pct   = _clean_pct(match.group(8))
                vbac_n           = _clean_number(match.group(9))
                vbac_pct         = _clean_pct(match.group(10))
            else:
                # Fallback: split on whitespace
                parts = line.split()
                num_start = None
                for i, p in enumerate(parts):
                    cleaned = p.replace(",", "")
                    if cleaned.isdigit() and int(cleaned) > 1:
                        num_start = i
                        break

                if num_start is None or num_start < 1:
                    continue

                facility_name = " ".join(parts[:num_start])
                nums = parts[num_start:]

                if len(nums) < 9:
                    logger.debug(
                        "[MA] Skipping short Table 20 row: %s (%d nums)",
                        facility_name, len(nums),
                    )
                    continue

                deliveries       = _clean_number(nums[0])
                total_ces_n      = _clean_number(nums[1])
                total_ces_pct    = _clean_pct(nums[2])
                primary_ces_n    = _clean_number(nums[3])
                primary_ces_pct  = _clean_pct(nums[4])
                repeat_ces_n     = _clean_number(nums[5])
                repeat_ces_pct   = _clean_pct(nums[6])
                vbac_n           = _clean_number(nums[7])
                vbac_pct         = _clean_pct(nums[8]) if len(nums) > 8 else None

            facility_name = _normalize_facility_name(facility_name)
            deliveries_int = int(deliveries) if deliveries else None

            if total_ces_pct is not None:
                records.append(self._make_record(
                    facility_name=facility_name,
                    measure_id="dph_total_cesarean_rate",
                    measure_name="Total cesarean delivery rate",
                    value=total_ces_pct,
                    denominator=deliveries_int,
                    additional={"total_cesareans_n": int(total_ces_n) if total_ces_n else None},
                ))

            if primary_ces_pct is not None:
                records.append(self._make_record(
                    facility_name=facility_name,
                    measure_id="dph_primary_cesarean_rate",
                    measure_name="Primary cesarean delivery rate",
                    value=primary_ces_pct,
                    denominator=deliveries_int,
                    additional={"primary_cesareans_n": int(primary_ces_n) if primary_ces_n else None},
                ))

            if vbac_pct is not None:
                records.append(self._make_record(
                    facility_name=facility_name,
                    measure_id="dph_vbac_rate",
                    measure_name="VBAC rate (among repeat cesarean candidates)",
                    value=vbac_pct,
                    denominator=deliveries_int,
                    additional={"vbac_n": int(vbac_n) if vbac_n else None},
                ))

        pdf.close()
        logger.info("[MA] Table 20 produced %d records", len(records))
        return records

    # ------------------------------------------------------------------
    # Table 13 — Birth Characteristics
    # ------------------------------------------------------------------

    def _parse_table13(self) -> list[dict]:
        """
        Parse Table 13: Birth Characteristics by Facility.

        Columns: Births, LBW%, PublicPay%, AdeqPNC%, EarlyTerm%, LatePreterm%
        """
        import pdfplumber

        records: list[dict] = []
        pdf = pdfplumber.open(self.pdf_path)

        page = pdf.pages[self.TABLE13_PAGE]
        text = page.extract_text()
        if not text:
            logger.warning("[MA] Could not extract text from Table 13 page")
            pdf.close()
            return records

        lines = text.split("\n")
        parsing = False

        for line in lines:
            line = line.strip()
            if not line:
                continue

            if line.startswith("State Total"):
                parsing = True
                continue

            if not parsing:
                continue

            if line.startswith("1") and (
                "facility" in line.lower() or "birth" in line.lower()
            ):
                break
            if line.startswith("Source:"):
                break
            if line.startswith("Othe"):
                break

            parts = line.split()
            num_start = None
            for i, p in enumerate(parts):
                cleaned = p.replace(",", "")
                if cleaned.isdigit() and int(cleaned) > 1:
                    num_start = i
                    break

            if num_start is None or num_start < 1:
                continue

            name_and_loc = " ".join(parts[:num_start])
            nums = parts[num_start:]

            if len(nums) < 6:
                logger.debug(
                    "[MA] Skipping short Table 13 row: %s (%d nums)",
                    name_and_loc, len(nums),
                )
                continue

            births            = _clean_number(nums[0])
            lbw_pct           = _clean_pct(nums[1])
            # nums[2] = public_pay_pct (not stored as a metric here)
            adequate_pnc_pct  = _clean_pct(nums[3])
            # nums[4] = early_term_pct (not stored here)
            late_preterm_pct  = _clean_pct(nums[5])

            facility_name = _normalize_facility_name(name_and_loc)
            births_int = int(births) if births else None

            if lbw_pct is not None:
                records.append(self._make_record(
                    facility_name=facility_name,
                    measure_id="dph_low_birthweight_rate",
                    measure_name="Low birthweight rate (<2500g)",
                    value=lbw_pct,
                    denominator=births_int,
                    additional={},
                ))

            if adequate_pnc_pct is not None:
                records.append(self._make_record(
                    facility_name=facility_name,
                    measure_id="dph_adequate_prenatal_care_rate",
                    measure_name="Adequate prenatal care rate (Kotelchuck index)",
                    value=adequate_pnc_pct,
                    denominator=births_int,
                    additional={},
                ))

            if late_preterm_pct is not None:
                records.append(self._make_record(
                    facility_name=facility_name,
                    measure_id="dph_preterm_rate",
                    measure_name="Late preterm birth rate (34-36 weeks)",
                    value=late_preterm_pct,
                    denominator=births_int,
                    additional={},
                ))

        pdf.close()
        logger.info("[MA] Table 13 produced %d records", len(records))
        return records

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _make_record(
        self,
        *,
        facility_name: str,
        measure_id: str,
        measure_name: str,
        value: float,
        denominator: Optional[int],
        additional: dict,
    ) -> dict:
        return {
            "source_name": self.SOURCE_NAME,
            "source_year": self.SOURCE_YEAR,
            "entity_id": facility_name,
            "entity_type": "facility",
            "entity_name": facility_name,
            "entity_location": None,
            "measure_id": measure_id,
            "measure_name": measure_name,
            "measure_value": value,
            "measure_unit": "percent",
            "measure_denominator": denominator,
            "additional_data": additional,
        }
