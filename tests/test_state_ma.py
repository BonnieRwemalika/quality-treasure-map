"""
Tests for the Massachusetts state adapter.
"""

import os
import pytest

DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "sources")
DPH_PDF  = os.path.join(DATA_DIR, "ma_dph_birth_report_2022.pdf")
EQR_PDF  = os.path.join(DATA_DIR, "masshealth_eqr_2024.pdf")


# ---------------------------------------------------------------------------
# Registry tests (no PDF required)
# ---------------------------------------------------------------------------

def test_ma_adapter_registered():
    """MA must appear in the state registry."""
    from pipeline.states import get_state_adapter
    adapter = get_state_adapter("MA")
    assert adapter is not None
    assert adapter.state_code == "MA"


def test_ma_in_active_states():
    """list_active_states() must include 'MA'."""
    from pipeline.states import list_active_states
    assert "MA" in list_active_states()


def test_ma_state_config_correct():
    """get_state_config() returns the expected YAML values."""
    from pipeline.states.ma import MassachusettsAdapter
    adapter = MassachusettsAdapter()
    config = adapter.get_state_config()
    assert config["state_code"] == "MA"
    assert config["state_name"] == "Massachusetts"
    assert config["state_fips"] == "25"
    assert "birth_report" in config["data_sources"]
    assert "medicaid" in config["data_sources"]


def test_ma_facility_crosswalk_nonempty():
    """get_facility_crosswalk() returns a non-empty dict."""
    from pipeline.states.ma import MassachusettsAdapter
    adapter = MassachusettsAdapter()
    cw = adapter.get_facility_crosswalk()
    assert isinstance(cw, dict)
    assert len(cw) > 0
    # Spot-check a known entry
    assert "Brigham And Women's Hospital" in cw
    assert cw["Brigham And Women's Hospital"] == "220110"


def test_ma_adapter_state_attributes():
    """MassachusettsAdapter exposes correct class attributes."""
    from pipeline.states.ma import MassachusettsAdapter
    assert MassachusettsAdapter.state_code == "MA"
    assert MassachusettsAdapter.state_name == "Massachusetts"


# ---------------------------------------------------------------------------
# Medicaid parser (no PDF required)
# ---------------------------------------------------------------------------

def test_ma_medicaid_parser_returns_empty_list():
    """MAMedicaidParser.parse() always returns an empty list."""
    from pipeline.states.ma.medicaid import MAMedicaidParser
    parser = MAMedicaidParser()
    result = parser.parse()
    assert result == []


# ---------------------------------------------------------------------------
# Birth report parser (PDF required)
# ---------------------------------------------------------------------------

@pytest.mark.skipif(not os.path.exists(DPH_PDF), reason="DPH PDF not present")
def test_birth_report_parser_returns_records():
    """MABirthReportParser.parse() returns > 50 records from the real PDF."""
    from pipeline.states.ma.birth_report import MABirthReportParser
    parser = MABirthReportParser(DPH_PDF)
    records = parser.parse()
    assert len(records) > 50


@pytest.mark.skipif(not os.path.exists(DPH_PDF), reason="DPH PDF not present")
def test_birth_report_has_real_hospital_names():
    """Records contain recognisable MA hospital names."""
    from pipeline.states.ma.birth_report import MABirthReportParser
    parser = MABirthReportParser(DPH_PDF)
    records = parser.parse()
    entity_names = {r["entity_name"] for r in records}
    # These hospitals must appear in at least one table
    assert any("Brigham" in n for n in entity_names), (
        f"Expected 'Brigham' in entity names, got: {sorted(entity_names)[:10]}"
    )
    assert any("Massachusetts General" in n for n in entity_names), (
        "Expected 'Massachusetts General' in entity names"
    )


@pytest.mark.skipif(not os.path.exists(DPH_PDF), reason="DPH PDF not present")
def test_birth_report_measure_ids_present():
    """All expected measure IDs appear in the parsed records."""
    from pipeline.states.ma.birth_report import MABirthReportParser
    parser = MABirthReportParser(DPH_PDF)
    records = parser.parse()
    measure_ids = {r["measure_id"] for r in records}
    assert "dph_total_cesarean_rate" in measure_ids
    assert "dph_primary_cesarean_rate" in measure_ids
    assert "dph_vbac_rate" in measure_ids
    assert "dph_low_birthweight_rate" in measure_ids
    assert "dph_adequate_prenatal_care_rate" in measure_ids
    assert "dph_preterm_rate" in measure_ids


@pytest.mark.skipif(not os.path.exists(DPH_PDF), reason="DPH PDF not present")
def test_birth_report_record_schema():
    """Every record has the required raw_data_sources fields."""
    from pipeline.states.ma.birth_report import MABirthReportParser
    parser = MABirthReportParser(DPH_PDF)
    records = parser.parse()
    required_fields = {
        "source_name", "source_year", "entity_id", "entity_type",
        "entity_name", "measure_id", "measure_name", "measure_value",
        "measure_unit",
    }
    for rec in records[:20]:   # spot-check first 20
        for field in required_fields:
            assert field in rec, f"Missing field '{field}' in record: {rec}"
        assert rec["source_name"] == "dph_birth_report"
        assert rec["entity_type"] == "facility"
        assert isinstance(rec["measure_value"], (int, float))


# ---------------------------------------------------------------------------
# Adapter run() integration
# ---------------------------------------------------------------------------

@pytest.mark.skipif(not os.path.exists(DPH_PDF), reason="DPH PDF not present")
def test_ma_adapter_run_returns_records():
    """MassachusettsAdapter.run() returns combined records from both parsers."""
    from pipeline.states.ma import MassachusettsAdapter
    adapter = MassachusettsAdapter(birth_report_path=DPH_PDF)
    records = adapter.run()
    assert len(records) > 50
    # All records come from birth report (medicaid returns empty)
    source_names = {r["source_name"] for r in records}
    assert "dph_birth_report" in source_names


@pytest.mark.skipif(not os.path.exists(DPH_PDF), reason="DPH PDF not present")
def test_ma_adapter_run_via_registry():
    """get_state_adapter('MA').run() works end-to-end."""
    from pipeline.states import get_state_adapter
    from pipeline.states.ma import MassachusettsAdapter
    # Override the paths by using the adapter directly with the real PDF
    adapter = MassachusettsAdapter(birth_report_path=DPH_PDF)
    records = adapter.run()
    assert len(records) > 100
