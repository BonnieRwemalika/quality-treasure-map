import pytest
import sqlite3
from pipeline.db import init_db, insert_metric_records, insert_entity_score, get_entity_score, get_all_facilities
from pipeline.models import MetricRecord, EntityScore, DomainScore


@pytest.fixture
def db_path(tmp_path):
    return str(tmp_path / "test.db")

@pytest.fixture
def db(db_path):
    conn = init_db(db_path)
    yield conn
    conn.close()

def test_init_creates_tables(db):
    cursor = db.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = {row[0] for row in cursor.fetchall()}
    assert "metric_records" in tables
    assert "entity_scores" in tables
    assert "guideline_scores" in tables

def test_insert_and_retrieve_metric_records(db):
    records = [
        MetricRecord(entity_id="123", entity_type="facility", entity_name="Test Hospital",
            guideline_id="ACOG-OCC-1", domain="labor_delivery", metric_value=25.5,
            metric_unit="percent", data_tier="T1", data_source="leapfrog",
            reporting_period="2024", benchmark_value=23.9, benchmark_source="ACOG"),
    ]
    insert_metric_records(db, records)
    cursor = db.execute("SELECT COUNT(*) FROM metric_records")
    assert cursor.fetchone()[0] == 1

def test_insert_and_retrieve_entity_score(db):
    domain = DomainScore("labor_delivery", 82.0, 70.0, 7, 5, 1, 1)
    entity = EntityScore(entity_id="123", entity_type="facility", entity_name="Test Hospital",
        composite_score=78.0, domain_scores={"labor_delivery": domain},
        coverage_pct=62.0, score_basis="direct")
    insert_entity_score(db, entity)
    result = get_entity_score(db, "123")
    assert result is not None
    assert result["composite_score"] == 78.0

def test_get_all_facilities(db):
    domain = DomainScore("labor_delivery", 82.0, 70.0, 7, 5, 1, 1)
    for i, name in enumerate(["Hospital A", "Hospital B"]):
        entity = EntityScore(entity_id=str(i), entity_type="facility", entity_name=name,
            composite_score=78.0 + i, domain_scores={"labor_delivery": domain},
            coverage_pct=62.0, score_basis="direct")
        insert_entity_score(db, entity)
    results = get_all_facilities(db)
    assert len(results) == 2
