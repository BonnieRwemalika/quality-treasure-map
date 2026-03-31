import json
import sqlite3
import pytest
from pipeline.db import init_db, insert_utilization_score, get_utilization_score


@pytest.fixture
def conn():
    c = init_db(":memory:")
    yield c
    c.close()


def test_utilization_scores_table_exists(conn):
    tables = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name='utilization_scores'"
    ).fetchall()
    assert len(tables) == 1


def test_insert_and_query_utilization_score(conn):
    detail = {
        "peer_comparison": {"score": 85.0, "code_coverage": 73.3},
        "volume_adequacy": {"score": 71.0, "detected_count": 7},
        "payer_diversity": {"score": 50.0, "is_single_payer": True},
        "billing_quality": {"score": 87.0, "charge_score": 100},
    }
    insert_utilization_score(conn, {
        "npi": "1234567890",
        "provider_name": "Test Provider",
        "taxonomy_code": "207V00000X",
        "is_subspecialist": False,
        "state": "MA",
        "peer_comparison_score": 85.0,
        "volume_adequacy_score": 71.0,
        "payer_diversity_score": 50.0,
        "billing_quality_score": 87.0,
        "utilization_composite": 73.2,
        "acog_composite": 68.0,
        "overall_composite": 70.1,
        "detail_json": json.dumps(detail),
    })
    result = get_utilization_score(conn, "1234567890")
    assert result is not None
    assert result["npi"] == "1234567890"
    assert result["peer_comparison_score"] == 85.0
    assert result["overall_composite"] == 70.1
    parsed = json.loads(result["detail_json"])
    assert parsed["peer_comparison"]["score"] == 85.0
