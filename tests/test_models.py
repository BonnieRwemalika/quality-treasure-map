import pytest
from pipeline.models import MetricRecord, GuidelineConfig, DomainScore, EntityScore


def test_metric_record_creation():
    record = MetricRecord(
        entity_id="1234567890",
        entity_type="facility",
        entity_name="Test Hospital",
        guideline_id="ACOG-OCC-1",
        domain="labor_delivery",
        metric_value=25.5,
        metric_unit="percent",
        data_tier="T1",
        data_source="leapfrog",
        reporting_period="2024",
        benchmark_value=23.9,
        benchmark_source="ACOG",
    )
    assert record.entity_id == "1234567890"
    assert record.entity_type == "facility"
    assert record.metric_value == 25.5


def test_guideline_config_from_dict():
    data = {
        "guideline_id": "ACOG-OCC-1",
        "domain": "labor_delivery",
        "acog_document": "Obstetric Care Consensus #1",
        "metric_name": "NTSV C-section rate",
        "metric_unit": "percent",
        "scoring_method": "threshold",
        "target": 23.9,
        "worst": 40.0,
        "direction": "lower_is_better",
        "clinical_weight": 1.0,
        "data_tier": "T1",
        "data_source": "leapfrog",
        "applies_to": "facility",
    }
    config = GuidelineConfig(**data)
    assert config.guideline_id == "ACOG-OCC-1"
    assert config.scoring_method == "threshold"
    assert config.target == 23.9


def test_domain_score_creation():
    score = DomainScore(
        domain="labor_delivery",
        score=82.0,
        coverage_pct=70.0,
        guideline_count=7,
        t1_count=5,
        t2_count=1,
        t3_count=1,
    )
    assert score.score == 82.0
    assert score.coverage_pct == 70.0


def test_entity_score_creation():
    domain = DomainScore(
        domain="labor_delivery", score=82.0, coverage_pct=70.0,
        guideline_count=7, t1_count=5, t2_count=1, t3_count=1,
    )
    entity = EntityScore(
        entity_id="1234567890",
        entity_type="facility",
        entity_name="Test Hospital",
        composite_score=78.0,
        domain_scores={"labor_delivery": domain},
        coverage_pct=62.0,
        score_basis="direct",
    )
    assert entity.composite_score == 78.0
    assert "labor_delivery" in entity.domain_scores


def test_domain_score_to_dict():
    score = DomainScore(
        domain="labor_delivery", score=82.0, coverage_pct=70.0,
        guideline_count=7, t1_count=5, t2_count=1, t3_count=1,
    )
    d = score.to_dict()
    assert d["score"] == 82.0
    assert d["t1"] == 5
