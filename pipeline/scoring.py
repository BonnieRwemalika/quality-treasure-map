from pipeline.models import GuidelineConfig, DomainScore

TIER_MULTIPLIERS = {"T1": 1.0, "T2": 0.75, "T3": 0.5}

DOMAIN_WEIGHTS = {
    "labor_delivery": 0.25,
    "prenatal": 0.20,
    "maternal_safety": 0.20,
    "postpartum": 0.15,
    "gynecologic": 0.10,
    "equity_mental_health": 0.10,
}


def compute_raw_score(metric_value: float, config: GuidelineConfig) -> float:
    if config.scoring_method == "binary":
        return 100.0 if metric_value >= 1.0 else 0.0

    if config.scoring_method == "percentile":
        if config.direction == "lower_is_better":
            return (1.0 - metric_value) * 100.0
        return metric_value * 100.0

    # Threshold-based
    if config.direction == "lower_is_better":
        if metric_value <= config.target:
            return 100.0
        return max(0.0, 100.0 - ((metric_value - config.target) / (config.worst - config.target)) * 100.0)
    else:
        if metric_value >= config.target:
            return 100.0
        return max(0.0, 100.0 - ((config.target - metric_value) / (config.target - config.worst)) * 100.0)


def apply_tier_multiplier(raw_score: float, data_tier: str) -> float:
    return raw_score * TIER_MULTIPLIERS.get(data_tier, 1.0)


def compute_domain_score(domain, guideline_scores, total_guidelines):
    t1_t2_count = sum(1 for g in guideline_scores if g["data_tier"] in ("T1", "T2"))
    if t1_t2_count < 2:
        return None
    weighted_sum = sum(g["adjusted_score"] * g["clinical_weight"] for g in guideline_scores)
    weight_sum = sum(g["clinical_weight"] for g in guideline_scores)
    score = weighted_sum / weight_sum if weight_sum > 0 else 0.0
    t1 = sum(1 for g in guideline_scores if g["data_tier"] == "T1")
    t2 = sum(1 for g in guideline_scores if g["data_tier"] == "T2")
    t3 = sum(1 for g in guideline_scores if g["data_tier"] == "T3")
    coverage = ((t1 + t2) / total_guidelines * 100.0) if total_guidelines > 0 else 0.0
    return DomainScore(domain=domain, score=round(score, 1), coverage_pct=round(coverage, 1),
        guideline_count=len(guideline_scores), t1_count=t1, t2_count=t2, t3_count=t3)


def compute_composite_score(domain_scores, weights):
    if len(domain_scores) < 3:
        return None, None
    scored_weight_sum = sum(weights[d] for d in domain_scores)
    weighted_score_sum = sum(ds.score * weights[d] for d, ds in domain_scores.items())
    composite = weighted_score_sum / scored_weight_sum
    all_t1_t2 = sum(ds.t1_count + ds.t2_count for ds in domain_scores.values())
    all_total = sum(ds.guideline_count for ds in domain_scores.values())
    coverage = (all_t1_t2 / all_total * 100.0) if all_total > 0 else 0.0
    return round(composite, 1), round(coverage, 1)
