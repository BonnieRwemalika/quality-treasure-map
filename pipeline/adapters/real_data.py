"""
Real data adapters for the ACOG Quality Scoring pipeline.

Parses downloaded data files from MA DPH, CMS, NPPES, and MassHealth EQR
into a unified format for the raw_data_sources Supabase table.
"""

import csv
import json
import logging
import os
import re
from typing import Optional

logger = logging.getLogger(__name__)

DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "data", "sources")


# ---------------------------------------------------------------------------
# Utility helpers
# ---------------------------------------------------------------------------

def _clean_number(val: str) -> Optional[float]:
    """Parse a numeric string, returning None for suppressed or missing values."""
    if val is None:
        return None
    val = val.strip()
    if not val or val in ("--", "--4", "--8", "***", "N/A", "Not Available", ""):
        return None
    # Remove commas from numbers like "6,658"
    val = val.replace(",", "")
    try:
        return float(val)
    except ValueError:
        return None


def _clean_pct(val: str) -> Optional[float]:
    """Parse a percentage string (may or may not have '%' sign)."""
    if val is None:
        return None
    val = val.strip().replace("%", "")
    return _clean_number(val)


def _normalize_facility_name(name: str) -> str:
    """Normalize facility names for cross-source matching."""
    name = name.strip()
    # Replace curly quotes and special chars
    name = name.replace("\u2019", "'").replace("\u2018", "'")
    name = name.replace("\u201c", '"').replace("\u201d", '"')
    return name


# ---------------------------------------------------------------------------
# 1. DPH Birth Report — Table 20 (C-section / VBAC)
# ---------------------------------------------------------------------------

def parse_dph_table20(pdf_path: str) -> list[dict]:
    """
    Parse Table 20: Cesarean Deliveries and VBACs from the MA DPH Birth Report.
    Uses text extraction (not table extraction) for more reliable parsing.
    """
    import pdfplumber

    records = []
    pdf = pdfplumber.open(pdf_path)

    # Table 20 is on page 46 (0-indexed: 45)
    page = pdf.pages[45]
    text = page.extract_text()
    if not text:
        logger.warning("Could not extract text from page 46")
        pdf.close()
        return records

    lines = text.split("\n")
    # Skip header lines until we find "State Total"
    parsing = False
    for line in lines:
        line = line.strip()
        if not line:
            continue

        if line.startswith("State Total"):
            parsing = True
            # Don't include state total as a facility
            continue

        if not parsing:
            continue

        # Stop at footnotes
        if line.startswith("1") and "births" in line.lower():
            break
        if line.startswith("Source:"):
            break

        # Each data line: Facility Name  <numbers>
        # Numbers are: Deliveries, TotalCesN, TotalCes%, PrimCesN, PrimCes%, RepeatCesN, RepeatCes%, VBACN, VBAC%
        # Use regex to split facility name from numeric data
        # Find the first number (occurrence deliveries) which is typically a large number
        match = re.match(r'^(.+?)\s+([\d,]+)\s+([\d,]+)\s+([\d.]+)\s+([\d,]+)\s+([\d.]+)\s+([\d,]+)\s+([\d.]+)\s+(.+?)\s+([\d.]+)$', line)
        if not match:
            # Try pattern with suppressed values (--4)
            match = re.match(r'^(.+?)\s+([\d,]+)\s+([\d,]+)\s+([\d.]+)\s+([\d,]+)\s+([\d.]+)\s+([\d,]+)\s+([\d.]+)\s+(.+?)\s+(.+)$', line)
        if not match:
            # Simpler: split on whitespace, facility name is everything before the first pure number
            parts = line.split()
            # Find index of first part that looks like a number (deliveries count)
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
                logger.debug(f"Skipping short row: {facility_name} ({len(nums)} numbers)")
                continue

            deliveries = _clean_number(nums[0])
            total_ces_n = _clean_number(nums[1])
            total_ces_pct = _clean_pct(nums[2])
            primary_ces_n = _clean_number(nums[3])
            primary_ces_pct = _clean_pct(nums[4])
            repeat_ces_n = _clean_number(nums[5])
            repeat_ces_pct = _clean_pct(nums[6])
            vbac_n = _clean_number(nums[7])
            vbac_pct = _clean_pct(nums[8]) if len(nums) > 8 else None
        else:
            facility_name = match.group(1).strip()
            deliveries = _clean_number(match.group(2))
            total_ces_n = _clean_number(match.group(3))
            total_ces_pct = _clean_pct(match.group(4))
            primary_ces_n = _clean_number(match.group(5))
            primary_ces_pct = _clean_pct(match.group(6))
            repeat_ces_n = _clean_number(match.group(7))
            repeat_ces_pct = _clean_pct(match.group(8))
            vbac_raw = match.group(9)
            vbac_pct_raw = match.group(10)
            vbac_n = _clean_number(vbac_raw)
            vbac_pct = _clean_pct(vbac_pct_raw)

        facility_name = _normalize_facility_name(facility_name)
        deliveries_int = int(deliveries) if deliveries else None

        if total_ces_pct is not None:
            records.append({
                "source_name": "dph_birth_report",
                "source_year": "2022",
                "entity_id": facility_name,
                "entity_type": "facility",
                "entity_name": facility_name,
                "entity_location": None,
                "measure_id": "dph_total_cesarean_rate",
                "measure_name": "Total cesarean delivery rate",
                "measure_value": total_ces_pct,
                "measure_unit": "percent",
                "measure_denominator": deliveries_int,
                "additional_data": {"total_cesareans_n": int(total_ces_n) if total_ces_n else None},
            })

        if primary_ces_pct is not None:
            records.append({
                "source_name": "dph_birth_report",
                "source_year": "2022",
                "entity_id": facility_name,
                "entity_type": "facility",
                "entity_name": facility_name,
                "entity_location": None,
                "measure_id": "dph_primary_cesarean_rate",
                "measure_name": "Primary cesarean delivery rate",
                "measure_value": primary_ces_pct,
                "measure_unit": "percent",
                "measure_denominator": deliveries_int,
                "additional_data": {"primary_cesareans_n": int(primary_ces_n) if primary_ces_n else None},
            })

        if vbac_pct is not None:
            records.append({
                "source_name": "dph_birth_report",
                "source_year": "2022",
                "entity_id": facility_name,
                "entity_type": "facility",
                "entity_name": facility_name,
                "entity_location": None,
                "measure_id": "dph_vbac_rate",
                "measure_name": "VBAC rate (among repeat cesarean candidates)",
                "measure_value": vbac_pct,
                "measure_unit": "percent",
                "measure_denominator": deliveries_int,
                "additional_data": {"vbac_n": int(vbac_n) if vbac_n else None},
            })

    pdf.close()
    logger.info(f"Parsed {len(records)} records from DPH Table 20 (C-section/VBAC)")
    return records


# ---------------------------------------------------------------------------
# 2. DPH Birth Report — Table 13 (Birth Characteristics)
# ---------------------------------------------------------------------------

def parse_dph_table13(pdf_path: str) -> list[dict]:
    """
    Parse Table 13: Birth Characteristics by Facility from the MA DPH Birth Report.
    """
    import pdfplumber

    records = []
    pdf = pdfplumber.open(pdf_path)

    # Table 13 is on page 30 (0-indexed: 29)
    page = pdf.pages[29]
    text = page.extract_text()
    if not text:
        logger.warning("Could not extract text from page 30")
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

        if line.startswith("1") and ("facility" in line.lower() or "birth" in line.lower()):
            break
        if line.startswith("Source:"):
            break
        if line.startswith("Othe"):
            break

        # Table 13 format:
        # FacilityName Location Births LBW% PublicPay% AdeqPNC% EarlyTerm% LatePreterm%
        parts = line.split()

        # Find first numeric part (births count) - skip location words
        num_start = None
        for i, p in enumerate(parts):
            cleaned = p.replace(",", "")
            if cleaned.isdigit() and int(cleaned) > 1:
                num_start = i
                break

        if num_start is None or num_start < 1:
            continue

        # The word just before the number is the location (city)
        # But facility name + location are mixed. We need to split.
        # The location is typically the last word(s) before the first number.
        # Known locations are single words (cities), so the last word before numbers is the location.
        # However, some like "Great Barrington", "New Bedford", "Fall River", "Oak Bluffs" are two words.
        # Strategy: everything before the numbers is "facility + location"
        # We'll store facility_and_location and parse facility name from other tables.

        name_and_loc = " ".join(parts[:num_start])
        nums = parts[num_start:]

        if len(nums) < 6:
            logger.debug(f"Skipping short row: {name_and_loc} ({len(nums)} numbers)")
            continue

        births = _clean_number(nums[0])
        lbw_pct = _clean_pct(nums[1])
        public_pay_pct = _clean_pct(nums[2])
        adequate_pnc_pct = _clean_pct(nums[3])
        early_term_pct = _clean_pct(nums[4])
        late_preterm_pct = _clean_pct(nums[5])

        # Try to separate facility name from location
        # Use the known facility names from Table 20 as reference
        # For now, store the full string and we'll match later
        facility_name = _normalize_facility_name(name_and_loc)
        births_int = int(births) if births else None

        if lbw_pct is not None:
            records.append({
                "source_name": "dph_birth_report",
                "source_year": "2022",
                "entity_id": facility_name,
                "entity_type": "facility",
                "entity_name": facility_name,
                "entity_location": None,
                "measure_id": "dph_low_birthweight_rate",
                "measure_name": "Low birthweight rate (<2500g)",
                "measure_value": lbw_pct,
                "measure_unit": "percent",
                "measure_denominator": births_int,
                "additional_data": {},
            })

        if adequate_pnc_pct is not None:
            records.append({
                "source_name": "dph_birth_report",
                "source_year": "2022",
                "entity_id": facility_name,
                "entity_type": "facility",
                "entity_name": facility_name,
                "entity_location": None,
                "measure_id": "dph_adequate_prenatal_care_rate",
                "measure_name": "Adequate prenatal care rate (Kotelchuck index)",
                "measure_value": adequate_pnc_pct,
                "measure_unit": "percent",
                "measure_denominator": births_int,
                "additional_data": {},
            })

        if late_preterm_pct is not None:
            records.append({
                "source_name": "dph_birth_report",
                "source_year": "2022",
                "entity_id": facility_name,
                "entity_type": "facility",
                "entity_name": facility_name,
                "entity_location": None,
                "measure_id": "dph_preterm_rate",
                "measure_name": "Late preterm birth rate (34-36 weeks)",
                "measure_value": late_preterm_pct,
                "measure_unit": "percent",
                "measure_denominator": births_int,
                "additional_data": {},
            })

    pdf.close()
    logger.info(f"Parsed {len(records)} records from DPH Table 13 (Birth Characteristics)")
    return records


def parse_dph_birth_report(pdf_path: str = None) -> list[dict]:
    """Parse both Table 13 and Table 20 from the MA DPH Birth Report."""
    if pdf_path is None:
        pdf_path = os.path.join(DATA_DIR, "ma_dph_birth_report_2022.pdf")
    records = []
    records.extend(parse_dph_table20(pdf_path))
    records.extend(parse_dph_table13(pdf_path))
    return records


# ---------------------------------------------------------------------------
# 3. MassHealth EQR Report — HEDIS Measures
# ---------------------------------------------------------------------------

def parse_masshealth_eqr(pdf_path: str = None) -> list[dict]:
    """
    Parse HEDIS measure tables from the MassHealth EQR report.
    Extracts PPC (Prenatal and Postpartum Care) rates by MCO.
    """
    if pdf_path is None:
        pdf_path = os.path.join(DATA_DIR, "masshealth_eqr_2024.pdf")

    import pdfplumber

    records = []
    pdf = pdfplumber.open(pdf_path)

    # Page 29 (0-indexed: 28) has the HEDIS comparison table
    page = pdf.pages[28]
    tables = page.extract_tables()

    # Table 1 has the actual HEDIS rates
    if len(tables) < 2:
        logger.warning("Could not find HEDIS table on page 29")
        pdf.close()
        return records

    hedis_table = tables[1]
    mco_names = ["WellSense MCO", "Tufts MCO"]

    # Define the measures we care about (OB/GYN relevant)
    target_measures = {
        "Timeliness of Prenatal Care": ("ppc_prenatal_timeliness", "PPC - Timeliness of Prenatal Care"),
        "Postpartum Care": ("ppc_postpartum_care", "PPC - Postpartum Care"),
    }

    for row in hedis_table:
        if row is None or not row:
            continue

        # Find measure name in the row
        measure_name = None
        for cell in row:
            if cell and isinstance(cell, str):
                for target_key in target_measures:
                    if target_key in cell:
                        measure_name = target_key
                        break
            if measure_name:
                break

        if not measure_name:
            continue

        measure_id, measure_display = target_measures[measure_name]

        # Extract rates: WellSense is typically column 7, Tufts column 10, Weighted Mean column 13
        # But column indices vary with table extraction
        rates = []
        for cell in row:
            if cell and isinstance(cell, str):
                pct_match = re.search(r'(\d+\.\d+)%', cell)
                if pct_match:
                    rates.append(float(pct_match.group(1)))

        # Map rates to MCOs (WellSense, Tufts, Weighted Mean)
        mco_rate_map = {}
        if len(rates) >= 2:
            mco_rate_map["WellSense MCO"] = rates[0]
            mco_rate_map["Tufts MCO"] = rates[1]
        if len(rates) >= 3:
            mco_rate_map["Weighted Statewide Mean"] = rates[2]

        for mco_name, rate in mco_rate_map.items():
            records.append({
                "source_name": "masshealth_eqr",
                "source_year": "2024",
                "entity_id": mco_name,
                "entity_type": "mco",
                "entity_name": mco_name,
                "entity_location": "Massachusetts",
                "measure_id": measure_id,
                "measure_name": measure_display,
                "measure_value": rate,
                "measure_unit": "percent",
                "measure_denominator": None,
                "additional_data": {"measurement_year": "2023"},
            })

    pdf.close()
    logger.info(f"Parsed {len(records)} records from MassHealth EQR report")
    return records


# ---------------------------------------------------------------------------
# 4. CMS Hospital Info CSV
# ---------------------------------------------------------------------------

def parse_cms_hospital_info(csv_path: str = None) -> list[dict]:
    """Parse CMS Hospital Info CSV, filtering for MA hospitals."""
    if csv_path is None:
        csv_path = os.path.join(DATA_DIR, "cms_hospital_info.csv")

    records = []
    with open(csv_path, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            if row.get("State", "").strip() != "MA":
                continue

            facility_id = row.get("Facility ID", "").strip()
            hospital_name = row.get("Facility Name", "").strip()
            address = row.get("Address", "").strip()
            city = row.get("City/Town", "").strip()
            state = row.get("State", "").strip()
            zip_code = row.get("ZIP Code", "").strip()
            hospital_type = row.get("Hospital Type", "").strip()

            records.append({
                "source_name": "cms_hospital_info",
                "source_year": "2024",
                "entity_id": facility_id,
                "entity_type": "facility",
                "entity_name": hospital_name,
                "entity_location": f"{address}, {city}, {state} {zip_code}",
                "measure_id": "hospital_info",
                "measure_name": "Hospital basic information",
                "measure_value": None,
                "measure_unit": None,
                "measure_denominator": None,
                "additional_data": {
                    "address": address,
                    "city": city,
                    "state": state,
                    "zip_code": zip_code,
                    "hospital_type": hospital_type,
                    "ccn": facility_id,
                },
            })

    logger.info(f"Parsed {len(records)} MA hospitals from CMS Hospital Info")
    return records


# ---------------------------------------------------------------------------
# 5. NPPES Providers
# ---------------------------------------------------------------------------

def load_nppes_providers(json_path: str = None) -> list[dict]:
    """Load NPPES MA OB/GYN provider data."""
    if json_path is None:
        json_path = os.path.join(DATA_DIR, "nppes_ma_obgyn.json")

    with open(json_path, "r", encoding="utf-8") as f:
        providers = json.load(f)

    records = []
    for p in providers:
        npi = p.get("npi", "")
        first = p.get("first_name", "")
        last = p.get("last_name", "")
        credential = p.get("credential", "")
        name = f"{first} {last}".strip()
        if credential:
            name = f"{name}, {credential}"

        records.append({
            "source_name": "nppes",
            "source_year": "2024",
            "entity_id": str(npi),
            "entity_type": "provider",
            "entity_name": name,
            "entity_location": f"{p.get('practice_city', '')}, MA {p.get('practice_zip', '')}",
            "measure_id": "provider_info",
            "measure_name": "Provider NPI registry info",
            "measure_value": None,
            "measure_unit": None,
            "measure_denominator": None,
            "additional_data": {
                "taxonomy_code": p.get("taxonomy_code", ""),
                "taxonomy_desc": p.get("taxonomy_desc", ""),
                "gender": p.get("gender", ""),
                "practice_address": p.get("practice_address", ""),
            },
        })

    logger.info(f"Loaded {len(records)} providers from NPPES")
    return records


# ---------------------------------------------------------------------------
# 6. CMS Care Compare (Quality Measures)
# ---------------------------------------------------------------------------

def load_cms_care_compare(json_path: str = None) -> list[dict]:
    """Load CMS Care Compare MA quality measures."""
    if json_path is None:
        json_path = os.path.join(DATA_DIR, "cms_care_compare_ma.json")

    with open(json_path, "r", encoding="utf-8") as f:
        measures = json.load(f)

    records = []
    for m in measures:
        score = m.get("score", "")
        score_val = _clean_number(str(score)) if score else None

        records.append({
            "source_name": "cms_care_compare",
            "source_year": "2024",
            "entity_id": m.get("facility_id", ""),
            "entity_type": "facility",
            "entity_name": m.get("facility_name", ""),
            "entity_location": f"{m.get('citytown', '')}, {m.get('state', '')}",
            "measure_id": m.get("measure_id", ""),
            "measure_name": m.get("measure_name", ""),
            "measure_value": score_val,
            "measure_unit": "rate",
            "measure_denominator": _clean_number(str(m.get("denominator", ""))) if m.get("denominator") else None,
            "additional_data": {
                "compared_to_national": m.get("compared_to_national", ""),
                "lower_estimate": m.get("lower_estimate", ""),
                "higher_estimate": m.get("higher_estimate", ""),
                "start_date": m.get("start_date", ""),
                "end_date": m.get("end_date", ""),
            },
        })

    logger.info(f"Loaded {len(records)} measures from CMS Care Compare")
    return records


# ---------------------------------------------------------------------------
# 7. Ingest all sources to Supabase
# ---------------------------------------------------------------------------

def ingest_all_sources(supabase_client=None):
    """
    Run all parsers and upsert results to the raw_data_sources Supabase table.
    Returns a dict of source_name -> record_count.
    """
    all_records = {}

    # Parse each source
    logger.info("Parsing DPH Birth Report...")
    dph_records = parse_dph_birth_report()
    all_records["dph_birth_report"] = dph_records

    logger.info("Parsing MassHealth EQR report...")
    eqr_records = parse_masshealth_eqr()
    all_records["masshealth_eqr"] = eqr_records

    logger.info("Parsing CMS Hospital Info...")
    hospital_records = parse_cms_hospital_info()
    all_records["cms_hospital_info"] = hospital_records

    logger.info("Loading NPPES providers...")
    nppes_records = load_nppes_providers()
    all_records["nppes"] = nppes_records

    logger.info("Loading CMS Care Compare...")
    care_compare_records = load_cms_care_compare()
    all_records["cms_care_compare"] = care_compare_records

    # Summary
    counts = {}
    total = 0
    for source, recs in all_records.items():
        counts[source] = len(recs)
        total += len(recs)
        logger.info(f"  {source}: {len(recs)} records")
    logger.info(f"Total: {total} records across {len(all_records)} sources")

    # Push to Supabase if client provided
    if supabase_client is not None:
        _push_to_supabase(supabase_client, all_records)

    return counts


def _push_to_supabase(client, all_records: dict):
    """Upsert all parsed records to the raw_data_sources table."""
    for source_name, records in all_records.items():
        if not records:
            continue

        # Convert to Supabase-compatible format
        rows = []
        for r in records:
            row = {
                "source_name": r["source_name"],
                "source_year": r.get("source_year"),
                "entity_id": r["entity_id"],
                "entity_type": r["entity_type"],
                "entity_name": r["entity_name"],
                "entity_location": r.get("entity_location"),
                "measure_id": r.get("measure_id"),
                "measure_name": r.get("measure_name"),
                "measure_value": r.get("measure_value"),
                "measure_unit": r.get("measure_unit"),
                "measure_denominator": int(r["measure_denominator"]) if r.get("measure_denominator") else None,
                "additional_data": json.dumps(r.get("additional_data", {})),
            }
            rows.append(row)

        # Upsert in batches of 100
        batch_size = 100
        for i in range(0, len(rows), batch_size):
            batch = rows[i:i + batch_size]
            try:
                client.table("raw_data_sources").upsert(
                    batch,
                    on_conflict="source_name,entity_id,measure_id"
                ).execute()
            except Exception as e:
                logger.error(f"Failed to upsert batch {i//batch_size} for {source_name}: {e}")

        logger.info(f"Upserted {len(rows)} rows for {source_name}")
