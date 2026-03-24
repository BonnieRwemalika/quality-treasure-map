# tests/test_scoring.py
import pytest
from pipeline.scoring import compute_raw_score, apply_tier_multiplier, compute_domain_score, compute_composite_score
from pipeline.models import GuidelineConfig


def _make_config(**overrides):
    defaults = {
        "guideline_id": "TEST-1", "domain": "labor_delivery",
        "acog_document": "Test", "metric_name": "Test metric",
        "metric_unit": "percent", "scoring_method": "threshold",
        "target": 23.9, "worst": 40.0, "direction": "lower_is_better",
        "clinical_weight": 1.0, "data_tier": "T1", "data_source": "test",
        "applies_to": "facility",
    }
    defaults.update(overrides)
    return GuidelineConfig(**defaults)


def test_threshold_lower_is_better_at_target():
    config = _make_config(target=23.9, worst=40.0, direction="lower_is_better")
    assert compute_raw_score(23.9, config) == 100.0

def test_threshold_lower_is_better_below_target():
    config = _make_config(target=23.9, worst=40.0, direction="lower_is_better")
    assert compute_raw_score(20.0, config) == 100.0

def test_threshold_lower_is_better_above_target():
    config = _make_config(target=23.9, worst=40.0, direction="lower_is_better")
    score = compute_raw_score(31.95, config)
    assert abs(score - 50.0) < 0.1

def test_threshold_lower_is_better_at_worst():
    config = _make_config(target=23.9, worst=40.0, direction="lower_is_better")
    assert compute_raw_score(40.0, config) == 0.0

def test_threshold_lower_is_better_beyond_worst():
    config = _make_config(target=23.9, worst=40.0, direction="lower_is_better")
    assert compute_raw_score(50.0, config) == 0.0

def test_threshold_higher_is_better_at_target():
    config = _make_config(target=90.0, worst=50.0, direction="higher_is_better", scoring_method="threshold")
    assert compute_raw_score(90.0, config) == 100.0

def test_threshold_higher_is_better_above_target():
    config = _make_config(target=90.0, worst=50.0, direction="higher_is_better", scoring_method="threshold")
    assert compute_raw_score(95.0, config) == 100.0

def test_threshold_higher_is_better_below_target():
    config = _make_config(target=90.0, worst=50.0, direction="higher_is_better", scoring_method="threshold")
    score = compute_raw_score(70.0, config)
    assert abs(score - 50.0) < 0.1

def test_threshold_higher_is_better_at_worst():
    config = _make_config(target=90.0, worst=50.0, direction="higher_is_better", scoring_method="threshold")
    assert compute_raw_score(50.0, config) == 0.0

def test_binary_yes():
    config = _make_config(scoring_method="binary", target=None, worst=None)
    assert compute_raw_score(1.0, config) == 100.0

def test_binary_no():
    config = _make_config(scoring_method="binary", target=None, worst=None)
    assert compute_raw_score(0.0, config) == 0.0

def test_tier_multiplier_t1():
    assert apply_tier_multiplier(100.0, "T1") == 100.0

def test_tier_multiplier_t2():
    assert apply_tier_multiplier(100.0, "T2") == 75.0

def test_tier_multiplier_t3():
    assert apply_tier_multiplier(100.0, "T3") == 50.0

def test_domain_score_equal_weights():
    guideline_scores = [
        {"adjusted_score": 80.0, "clinical_weight": 1.0, "data_tier": "T1"},
        {"adjusted_score": 60.0, "clinical_weight": 1.0, "data_tier": "T2"},
    ]
    result = compute_domain_score("labor_delivery", guideline_scores, total_guidelines=10)
    assert abs(result.score - 70.0) < 0.1
    assert result.guideline_count == 2
    assert result.t1_count == 1
    assert result.t2_count == 1

def test_domain_score_insufficient_data():
    guideline_scores = [
        {"adjusted_score": 80.0, "clinical_weight": 1.0, "data_tier": "T3"},
    ]
    result = compute_domain_score("labor_delivery", guideline_scores, total_guidelines=10)
    assert result is None

def test_composite_score():
    from pipeline.models import DomainScore
    domain_scores = {
        "labor_delivery": DomainScore("labor_delivery", 80.0, 70.0, 7, 5, 1, 1),
        "prenatal": DomainScore("prenatal", 70.0, 60.0, 6, 3, 2, 1),
        "maternal_safety": DomainScore("maternal_safety", 90.0, 80.0, 5, 3, 2, 0),
    }
    weights = {
        "labor_delivery": 0.25, "prenatal": 0.20, "maternal_safety": 0.20,
        "postpartum": 0.15, "gynecologic": 0.10, "equity_mental_health": 0.10,
    }
    composite, coverage = compute_composite_score(domain_scores, weights)
    expected = (80.0 * 0.25 + 70.0 * 0.20 + 90.0 * 0.20) / 0.65
    assert abs(composite - expected) < 0.1

def test_composite_score_insufficient_domains():
    from pipeline.models import DomainScore
    domain_scores = {
        "labor_delivery": DomainScore("labor_delivery", 80.0, 70.0, 7, 5, 1, 1),
        "prenatal": DomainScore("prenatal", 70.0, 60.0, 6, 3, 2, 1),
    }
    weights = {
        "labor_delivery": 0.25, "prenatal": 0.20, "maternal_safety": 0.20,
        "postpartum": 0.15, "gynecologic": 0.10, "equity_mental_health": 0.10,
    }
    composite, coverage = compute_composite_score(domain_scores, weights)
    assert composite is None
