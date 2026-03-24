from dataclasses import dataclass, field
from typing import Optional


@dataclass
class MetricRecord:
    entity_id: str
    entity_type: str  # "facility" | "practice" | "provider"
    entity_name: str
    guideline_id: str
    domain: str
    metric_value: float
    metric_unit: str  # "percent" | "boolean" | "rate_per_10k" | "rate_per_1k"
    data_tier: str  # "T1" | "T2" | "T3"
    data_source: str
    reporting_period: str
    benchmark_value: Optional[float] = None
    benchmark_source: Optional[str] = None


@dataclass
class GuidelineConfig:
    guideline_id: str
    domain: str
    acog_document: str
    metric_name: str
    metric_unit: str
    scoring_method: str  # "threshold" | "percentile" | "binary"
    target: Optional[float]
    worst: Optional[float]
    direction: str  # "lower_is_better" | "higher_is_better"
    clinical_weight: float
    data_tier: str
    data_source: str
    applies_to: str  # "facility" | "provider" | "both"


@dataclass
class DomainScore:
    domain: str
    score: float
    coverage_pct: float
    guideline_count: int
    t1_count: int
    t2_count: int
    t3_count: int

    def to_dict(self) -> dict:
        return {
            "score": self.score,
            "coverage_pct": self.coverage_pct,
            "guideline_count": self.guideline_count,
            "t1": self.t1_count,
            "t2": self.t2_count,
            "t3": self.t3_count,
        }


@dataclass
class EntityScore:
    entity_id: str
    entity_type: str
    entity_name: str
    composite_score: float
    domain_scores: dict[str, DomainScore]
    coverage_pct: float
    score_basis: str  # "direct" | "facility-derived" | "aggregated" | "self-reported"
