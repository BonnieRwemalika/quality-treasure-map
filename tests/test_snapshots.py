import pytest
import json
from pipeline.snapshots import export_step1_snapshot, export_step2_snapshot, export_reproduce_content

def test_export_step1_snapshot(tmp_path):
    raw_data = {"leapfrog": [{"hospital_name": "BWH", "ntsv_csection_rate": 24.5}],
                "cms_care_compare": [{"facility_name": "BWH", "measure_id": "PC_07", "score": "10.2"}]}
    path = str(tmp_path / "step1.json")
    export_step1_snapshot(raw_data, path)
    with open(path) as f:
        data = json.load(f)
    assert "sources" in data
    assert len(data["sources"]) == 2

def test_export_step2_snapshot(tmp_path):
    from pipeline.models import MetricRecord
    records = [MetricRecord("220110", "facility", "BWH", "ACOG-OCC-1", "labor_delivery",
                     25.0, "percent", "T1", "leapfrog", "2024", 23.9, "ACOG")]
    path = str(tmp_path / "step2.json")
    export_step2_snapshot(records, path)
    with open(path) as f:
        data = json.load(f)
    assert "metric_records" in data
    assert len(data["metric_records"]) == 1

def test_export_reproduce_content(tmp_path):
    path = str(tmp_path / "reproduce.json")
    export_reproduce_content(path)
    with open(path) as f:
        data = json.load(f)
    assert "step1" in data
    assert "step2" in data
    assert "step3" in data
    assert "why" in data["step1"]
