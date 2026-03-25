"""Tests for real data adapters — PDF parsing, CSV parsing, JSON loading."""
import os
import pytest
from pipeline.adapters.real_data import (
    parse_dph_birth_report,
    parse_dph_table13,
    parse_dph_table20,
    parse_masshealth_eqr,
    parse_cms_hospital_info,
    load_nppes_providers,
    load_cms_care_compare,
    _clean_number,
    _clean_pct,
)

DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "sources")
DPH_PDF = os.path.join(DATA_DIR, "ma_dph_birth_report_2022.pdf")
EQR_PDF = os.path.join(DATA_DIR, "masshealth_eqr_2024.pdf")
CMS_CSV = os.path.join(DATA_DIR, "cms_hospital_info.csv")
NPPES_JSON = os.path.join(DATA_DIR, "nppes_ma_obgyn.json")
CMS_CC_JSON = os.path.join(DATA_DIR, "cms_care_compare_ma.json")


# ---------------------------------------------------------------------------
# Utility tests
# ---------------------------------------------------------------------------


def test_clean_number_valid():
    assert _clean_number("42.5") == 42.5
    assert _clean_number("6,658") == 6658.0


def test_clean_number_suppressed():
    assert _clean_number("--") is None
    assert _clean_number("--4") is None
    assert _clean_number("***") is None
    assert _clean_number("N/A") is None
    assert _clean_number("Not Available") is None
    assert _clean_number("") is None


def test_clean_pct():
    assert _clean_pct("94.58%") == 94.58
    assert _clean_pct("32.4") == 32.4
    assert _clean_pct("--8") is None


# ---------------------------------------------------------------------------
# DPH Birth Report — Table 20 (C-section / VBAC)
# ---------------------------------------------------------------------------


@pytest.mark.skipif(not os.path.exists(DPH_PDF), reason="DPH PDF not present")
def test_parse_dph_table20_returns_records():
    records = parse_dph_table20(DPH_PDF)
    assert len(records) > 50  # Should get ~120 records (42 facilities x 3 measures)


@pytest.mark.skipif(not os.path.exists(DPH_PDF), reason="DPH PDF not present")
def test_parse_dph_table20_has_expected_measures():
    records = parse_dph_table20(DPH_PDF)
    measure_ids = {r["measure_id"] for r in records}
    assert "dph_total_cesarean_rate" in measure_ids
    assert "dph_primary_cesarean_rate" in measure_ids
    assert "dph_vbac_rate" in measure_ids


@pytest.mark.skipif(not os.path.exists(DPH_PDF), reason="DPH PDF not present")
def test_parse_dph_table20_brigham():
    records = parse_dph_table20(DPH_PDF)
    brigham = [r for r in records if "Brigham" in r["entity_name"]]
    assert len(brigham) >= 2
    total_ces = [r for r in brigham if r["measure_id"] == "dph_total_cesarean_rate"]
    assert len(total_ces) == 1
    assert abs(total_ces[0]["measure_value"] - 33.3) < 0.1


# ---------------------------------------------------------------------------
# DPH Birth Report — Table 13 (Birth Characteristics)
# ---------------------------------------------------------------------------


@pytest.mark.skipif(not os.path.exists(DPH_PDF), reason="DPH PDF not present")
def test_parse_dph_table13_returns_records():
    records = parse_dph_table13(DPH_PDF)
    assert len(records) > 50


@pytest.mark.skipif(not os.path.exists(DPH_PDF), reason="DPH PDF not present")
def test_parse_dph_table13_has_expected_measures():
    records = parse_dph_table13(DPH_PDF)
    measure_ids = {r["measure_id"] for r in records}
    assert "dph_low_birthweight_rate" in measure_ids
    assert "dph_adequate_prenatal_care_rate" in measure_ids
    assert "dph_preterm_rate" in measure_ids


# ---------------------------------------------------------------------------
# Combined DPH parsing
# ---------------------------------------------------------------------------


@pytest.mark.skipif(not os.path.exists(DPH_PDF), reason="DPH PDF not present")
def test_parse_dph_birth_report_combined():
    records = parse_dph_birth_report(DPH_PDF)
    assert len(records) > 100  # Table 20 + Table 13


# ---------------------------------------------------------------------------
# MassHealth EQR
# ---------------------------------------------------------------------------


@pytest.mark.skipif(not os.path.exists(EQR_PDF), reason="EQR PDF not present")
def test_parse_masshealth_eqr():
    records = parse_masshealth_eqr(EQR_PDF)
    assert len(records) >= 4  # At least PPC prenatal + postpartum for 2 MCOs
    mco_names = {r["entity_name"] for r in records}
    assert "WellSense MCO" in mco_names
    assert "Tufts MCO" in mco_names


# ---------------------------------------------------------------------------
# CMS Hospital Info
# ---------------------------------------------------------------------------


@pytest.mark.skipif(not os.path.exists(CMS_CSV), reason="CMS CSV not present")
def test_parse_cms_hospital_info():
    records = parse_cms_hospital_info(CMS_CSV)
    assert len(records) > 50  # 84 MA hospitals
    assert all(r["entity_type"] == "facility" for r in records)
    assert all(r["source_name"] == "cms_hospital_info" for r in records)


# ---------------------------------------------------------------------------
# NPPES Providers
# ---------------------------------------------------------------------------


@pytest.mark.skipif(not os.path.exists(NPPES_JSON), reason="NPPES JSON not present")
def test_load_nppes_providers():
    records = load_nppes_providers(NPPES_JSON)
    assert len(records) == 692
    assert all(r["entity_type"] == "provider" for r in records)
    assert all(r["source_name"] == "nppes" for r in records)


# ---------------------------------------------------------------------------
# CMS Care Compare
# ---------------------------------------------------------------------------


@pytest.mark.skipif(not os.path.exists(CMS_CC_JSON), reason="CMS Care Compare JSON not present")
def test_load_cms_care_compare():
    records = load_cms_care_compare(CMS_CC_JSON)
    assert len(records) == 1300
    assert all(r["source_name"] == "cms_care_compare" for r in records)


# ---------------------------------------------------------------------------
# RealDPHAdapter
# ---------------------------------------------------------------------------


@pytest.mark.skipif(not os.path.exists(DPH_PDF), reason="DPH PDF not present")
def test_real_dph_adapter():
    from pipeline.adapters.real_leapfrog import RealDPHAdapter
    adapter = RealDPHAdapter()
    assert adapter.name == "dph_birth_report"
    records = adapter.run()
    assert len(records) > 100
    guideline_ids = {r.guideline_id for r in records}
    assert "ACOG-OCC-1" in guideline_ids
    assert "ACOG-PB-205" in guideline_ids
    assert "ACOG-OUTCOME-LBW" in guideline_ids
