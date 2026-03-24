import pytest
from pipeline.adapters.base import BaseAdapter
from pipeline.adapters.leapfrog import LeapfrogAdapter
from pipeline.adapters.cms import CMSAdapter
from pipeline.adapters.cdc_wonder import CDCWonderAdapter
from pipeline.adapters.nppes import NPPESAdapter
from pipeline.adapters.stubs import (
    CHIAStubAdapter,
    HEDISStubAdapter,
    MPQCStubAdapter,
    SelfAttestationStubAdapter,
)
from pipeline.models import MetricRecord


# ---------------------------------------------------------------------------
# BaseAdapter
# ---------------------------------------------------------------------------

def test_base_adapter_is_abstract():
    with pytest.raises(TypeError):
        BaseAdapter()


# ---------------------------------------------------------------------------
# LeapfrogAdapter
# ---------------------------------------------------------------------------

def test_leapfrog_adapter_name():
    adapter = LeapfrogAdapter()
    assert adapter.name == "leapfrog"
    assert adapter.state == "MA"


def test_leapfrog_transform_row():
    adapter = LeapfrogAdapter()
    row = {
        "hospital_name": "Test Hospital",
        "cms_id": "220110",
        "state": "MA",
        "ntsv_csection_rate": 25.5,
        "episiotomy_rate": 3.2,
        "breast_milk_feeding_rate": 85.0,
        "unexpected_newborn_complications": 2.1,
    }
    records = adapter.transform_row(row)
    assert len(records) == 4
    assert all(isinstance(r, MetricRecord) for r in records)
    csection = [r for r in records if r.guideline_id == "ACOG-OCC-1"]
    assert len(csection) == 1
    assert csection[0].metric_value == 25.5


def test_leapfrog_handles_missing_data():
    adapter = LeapfrogAdapter()
    row = {
        "hospital_name": "Test",
        "cms_id": "220110",
        "state": "MA",
        "ntsv_csection_rate": None,
        "episiotomy_rate": 3.2,
        "breast_milk_feeding_rate": 85.0,
        "unexpected_newborn_complications": 2.1,
    }
    records = adapter.transform_row(row)
    csection = [r for r in records if r.guideline_id == "ACOG-OCC-1"]
    assert len(csection) == 0


def test_leapfrog_run_produces_40_records():
    """10 hospitals x 4 metrics = 40 records for MA sample data."""
    adapter = LeapfrogAdapter()
    records = adapter.run()
    assert len(records) == 40
    assert all(isinstance(r, MetricRecord) for r in records)


# ---------------------------------------------------------------------------
# CMSAdapter
# ---------------------------------------------------------------------------

def test_cms_adapter_name():
    adapter = CMSAdapter()
    assert adapter.name == "cms_care_compare"


def test_cms_transform_row():
    adapter = CMSAdapter()
    row = {
        "facility_id": "220110",
        "facility_name": "BWH",
        "state": "MA",
        "measure_id": "PC_07",
        "score": "12.5",
    }
    records = adapter.transform_row(row)
    assert len(records) == 1
    assert records[0].guideline_id == "CMS-PC-07"
    assert records[0].metric_value == 12.5


def test_cms_transform_row_unknown_measure():
    adapter = CMSAdapter()
    row = {
        "facility_id": "220110",
        "facility_name": "BWH",
        "state": "MA",
        "measure_id": "UNKNOWN",
        "score": "5.0",
    }
    records = adapter.transform_row(row)
    assert records == []


def test_cms_transform_row_missing_score():
    adapter = CMSAdapter()
    row = {
        "facility_id": "220110",
        "facility_name": "BWH",
        "state": "MA",
        "measure_id": "PC_07",
        "score": "Not Available",
    }
    records = adapter.transform_row(row)
    assert records == []


def test_cms_run_produces_10_records():
    """10 hospitals x 1 measure = 10 records."""
    adapter = CMSAdapter()
    records = adapter.run()
    assert len(records) == 10


# ---------------------------------------------------------------------------
# CDCWonderAdapter
# ---------------------------------------------------------------------------

def test_cdc_wonder_adapter_name():
    adapter = CDCWonderAdapter()
    assert adapter.name == "cdc_wonder"


def test_cdc_wonder_transform_row():
    adapter = CDCWonderAdapter()
    row = {
        "state": "Massachusetts",
        "state_fips": "25",
        "year": "2023",
        "preterm_birth_rate": 9.8,
        "low_birthweight_rate": 7.5,
        "prenatal_care_first_trimester_pct": 82.3,
    }
    records = adapter.transform_row(row)
    assert len(records) == 30  # 3 metrics x 10 facilities
    assert all(r.entity_type == "facility" for r in records)
    assert all(r.data_tier == "T2" for r in records)
    facility_ids = {r.entity_id for r in records}
    assert len(facility_ids) == 10


def test_cdc_wonder_run_produces_30_records():
    """1 state row x 3 metrics x 10 facilities = 30 records."""
    adapter = CDCWonderAdapter()
    records = adapter.run()
    assert len(records) == 30


# ---------------------------------------------------------------------------
# NPPESAdapter
# ---------------------------------------------------------------------------

def test_nppes_adapter_name():
    adapter = NPPESAdapter()
    assert adapter.name == "nppes"


def test_nppes_returns_provider_records():
    adapter = NPPESAdapter()
    providers = adapter.collect()
    assert len(providers) > 0
    assert all("npi" in p for p in providers)


def test_nppes_transform_row_returns_empty():
    adapter = NPPESAdapter()
    row = {"npi": "1234567890", "first_name": "Test", "last_name": "Doctor"}
    assert adapter.transform_row(row) == []


def test_nppes_run_returns_empty_metric_records():
    """run() should produce 0 MetricRecords (entity resolution only)."""
    adapter = NPPESAdapter()
    records = adapter.run()
    assert records == []


# ---------------------------------------------------------------------------
# Stub adapters
# ---------------------------------------------------------------------------

def test_stub_adapters_return_sample_data():
    for AdapterClass in [
        CHIAStubAdapter,
        HEDISStubAdapter,
        MPQCStubAdapter,
        SelfAttestationStubAdapter,
    ]:
        adapter = AdapterClass()
        records = adapter.run()
        assert isinstance(records, list)


def test_stub_adapters_collect_empty():
    for AdapterClass in [
        CHIAStubAdapter,
        HEDISStubAdapter,
        MPQCStubAdapter,
        SelfAttestationStubAdapter,
    ]:
        adapter = AdapterClass()
        assert adapter.collect() == []


def test_stub_adapters_transform_row_empty():
    for AdapterClass in [
        CHIAStubAdapter,
        HEDISStubAdapter,
        MPQCStubAdapter,
        SelfAttestationStubAdapter,
    ]:
        adapter = AdapterClass()
        assert adapter.transform_row({}) == []
