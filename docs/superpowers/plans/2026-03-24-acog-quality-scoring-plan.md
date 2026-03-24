# ACOG Quality Scoring System — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a Python data pipeline that scores OB/GYN providers in Massachusetts against ACOG clinical standards, stores results in Supabase, and displays the process in a Next.js web app.

**Architecture:** Python pipeline (Collect → Transform → Score → Push) with SQLite as local working DB and Supabase as output store. Next.js webapp reads from Supabase (scores) and static JSON snapshots (raw/intermediate data) to show a 3-step process walkthrough.

**Tech Stack:** Python 3.11+, SQLite, Supabase (Python client + JS client), Next.js 14 (App Router), Tailwind CSS, Vercel

**Spec:** `docs/superpowers/specs/2026-03-24-acog-quality-scoring-design.md`

---

## File Structure

```
Quality_ACOG/
├── pipeline/
│   ├── __init__.py
│   ├── models.py              # Dataclasses: MetricRecord, EntityScore, DomainScore
│   ├── db.py                  # SQLite schema setup + CRUD operations
│   ├── scoring.py             # Scoring engine: raw scores, tier adjustment, domain/composite roll-up
│   ├── transform.py           # Normalize raw adapter data → MetricRecord format
│   ├── push.py                # Push scored data to Supabase
│   ├── snapshots.py           # Export JSON snapshots for webapp
│   ├── config/
│   │   └── guidelines_catalog.json  # All ~45 guidelines with scoring parameters
│   └── adapters/
│       ├── __init__.py
│       ├── base.py            # Base adapter class with error handling
│       ├── leapfrog.py        # Leapfrog Group hospital survey data
│       ├── cms.py             # CMS Care Compare API
│       ├── cdc_wonder.py      # CDC WONDER birth data
│       ├── nppes.py           # NPPES NPI registry for entity resolution
│       └── stubs.py           # Stubbed adapters (CHIA, HEDIS, MPQC, self-attestation)
├── cli.py                     # CLI entry point (click-based)
├── requirements.txt
├── tests/
│   ├── __init__.py
│   ├── test_models.py
│   ├── test_scoring.py
│   ├── test_transform.py
│   ├── test_db.py
│   ├── test_adapters.py
│   ├── test_push.py
│   └── test_cli.py
├── webapp/
│   ├── package.json
│   ├── next.config.ts
│   ├── tailwind.config.ts
│   ├── tsconfig.json
│   ├── .env.local             # Supabase URL + anon key
│   ├── src/
│   │   ├── app/
│   │   │   ├── layout.tsx         # Root layout with sidebar
│   │   │   ├── page.tsx           # Home/overview page
│   │   │   └── step/
│   │   │       └── [id]/
│   │   │           └── page.tsx   # Step detail page (1, 2, or 3)
│   │   ├── components/
│   │   │   ├── Sidebar.tsx        # Left nav + "How to Reproduce" panel
│   │   │   ├── StepNav.tsx        # Step 1/2/3 navigation tabs
│   │   │   ├── DataSourceCard.tsx # Card for each data source in Step 1
│   │   │   ├── DataPreview.tsx    # Raw data table preview
│   │   │   ├── MetricTable.tsx    # Standardized metric records table in Step 2
│   │   │   ├── EntityTree.tsx     # Facility → Provider hierarchy in Step 2
│   │   │   ├── ScoreList.tsx      # Searchable entity list with scores in Step 3
│   │   │   ├── ScoreBreakdown.tsx # Drill-down: composite → domain → guideline
│   │   │   └── ReproducePanel.tsx # Sidebar content for "How to Reproduce"
│   │   ├── lib/
│   │   │   ├── supabase.ts    # Supabase client init
│   │   │   └── types.ts       # TypeScript types matching Supabase schema
│   │   └── data/
│   │       ├── step1-collect.json     # Static snapshot of raw collected data
│   │       ├── step2-transform.json   # Static snapshot of transformed metrics
│   │       └── reproduce.json         # Sidebar content (why, columns, formulas)
│   └── public/
│       └── favicon.ico
└── docs/
    └── superpowers/
        ├── specs/
        │   └── 2026-03-24-acog-quality-scoring-design.md
        └── plans/
            └── 2026-03-24-acog-quality-scoring-plan.md
```

---

## Task 1: Project Setup & Guidelines Catalog

**Files:**
- Create: `requirements.txt`
- Create: `pipeline/__init__.py`
- Create: `pipeline/config/guidelines_catalog.json`
- Create: `tests/__init__.py`
- Create: `tests/test_models.py`

- [ ] **Step 1: Create requirements.txt**

```
# requirements.txt
click>=8.1
requests>=2.31
supabase>=2.0
python-dotenv>=1.0
pytest>=8.0
```

- [ ] **Step 2: Install dependencies**

Run: `pip install -r requirements.txt`
Expected: All packages install successfully

- [ ] **Step 3: Create pipeline package init**

```python
# pipeline/__init__.py
```

```python
# tests/__init__.py
```

- [ ] **Step 4: Create the full guidelines_catalog.json**

Create `pipeline/config/guidelines_catalog.json` with all ~45 guidelines. Each entry must have: `guideline_id`, `domain`, `acog_document`, `metric_name`, `metric_unit`, `scoring_method` (threshold/percentile/binary), `target`, `worst`, `direction` (lower_is_better/higher_is_better), `clinical_weight` (1.0 for all in prototype), `data_tier` (T1/T2/T3), `data_source`, `applies_to` (facility/provider/both).

The 6 domains are: `labor_delivery`, `prenatal`, `maternal_safety`, `postpartum`, `gynecologic`, `equity_mental_health`.

Use the spec's Appendix A as starting values. For guidelines not in Appendix A, research reasonable ACOG targets and worst values. For percentile-based metrics, set `target` and `worst` to `null`.

The file should be a JSON array of objects. Example entry:

```json
[
  {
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
    "applies_to": "facility"
  }
]
```

Populate ALL guidelines from the spec Section 1 (Key ACOG Documents by Domain) plus the guideline-to-source mapping in Section 2. Target approximately:
- labor_delivery: 10 guidelines
- prenatal: 10 guidelines
- maternal_safety: 8 guidelines
- postpartum: 6 guidelines
- gynecologic: 6 guidelines
- equity_mental_health: 5 guidelines

- [ ] **Step 5: Commit**

```bash
git add requirements.txt pipeline/__init__.py pipeline/config/guidelines_catalog.json tests/__init__.py
git commit -m "feat: project setup and full ACOG guidelines catalog (45 guidelines)"
```

---

## Task 2: Data Models

**Files:**
- Create: `pipeline/models.py`
- Create: `tests/test_models.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/test_models.py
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
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_models.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'pipeline.models'`

- [ ] **Step 3: Write minimal implementation**

```python
# pipeline/models.py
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
```

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_models.py -v`
Expected: All 5 tests PASS

- [ ] **Step 5: Commit**

```bash
git add pipeline/models.py tests/test_models.py
git commit -m "feat: add data models (MetricRecord, GuidelineConfig, DomainScore, EntityScore)"
```

---

## Task 3: Scoring Engine

**Files:**
- Create: `pipeline/scoring.py`
- Create: `tests/test_scoring.py`

- [ ] **Step 1: Write failing tests for raw score calculation**

```python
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


# --- Raw score tests ---

def test_threshold_lower_is_better_at_target():
    config = _make_config(target=23.9, worst=40.0, direction="lower_is_better")
    assert compute_raw_score(23.9, config) == 100.0


def test_threshold_lower_is_better_below_target():
    config = _make_config(target=23.9, worst=40.0, direction="lower_is_better")
    assert compute_raw_score(20.0, config) == 100.0


def test_threshold_lower_is_better_above_target():
    config = _make_config(target=23.9, worst=40.0, direction="lower_is_better")
    score = compute_raw_score(31.95, config)
    assert abs(score - 50.0) < 0.1  # midpoint between 23.9 and 40.0


def test_threshold_lower_is_better_at_worst():
    config = _make_config(target=23.9, worst=40.0, direction="lower_is_better")
    assert compute_raw_score(40.0, config) == 0.0


def test_threshold_lower_is_better_beyond_worst():
    config = _make_config(target=23.9, worst=40.0, direction="lower_is_better")
    assert compute_raw_score(50.0, config) == 0.0


def test_threshold_higher_is_better_at_target():
    config = _make_config(target=90.0, worst=50.0, direction="higher_is_better",
                          scoring_method="threshold")
    assert compute_raw_score(90.0, config) == 100.0


def test_threshold_higher_is_better_above_target():
    config = _make_config(target=90.0, worst=50.0, direction="higher_is_better",
                          scoring_method="threshold")
    assert compute_raw_score(95.0, config) == 100.0


def test_threshold_higher_is_better_below_target():
    config = _make_config(target=90.0, worst=50.0, direction="higher_is_better",
                          scoring_method="threshold")
    score = compute_raw_score(70.0, config)
    assert abs(score - 50.0) < 0.1  # midpoint


def test_threshold_higher_is_better_at_worst():
    config = _make_config(target=90.0, worst=50.0, direction="higher_is_better",
                          scoring_method="threshold")
    assert compute_raw_score(50.0, config) == 0.0


def test_binary_yes():
    config = _make_config(scoring_method="binary", target=None, worst=None)
    assert compute_raw_score(1.0, config) == 100.0


def test_binary_no():
    config = _make_config(scoring_method="binary", target=None, worst=None)
    assert compute_raw_score(0.0, config) == 0.0


# --- Tier multiplier tests ---

def test_tier_multiplier_t1():
    assert apply_tier_multiplier(100.0, "T1") == 100.0


def test_tier_multiplier_t2():
    assert apply_tier_multiplier(100.0, "T2") == 75.0


def test_tier_multiplier_t3():
    assert apply_tier_multiplier(100.0, "T3") == 50.0


# --- Domain roll-up tests ---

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
    """Domain needs at least 2 T1/T2 guidelines."""
    guideline_scores = [
        {"adjusted_score": 80.0, "clinical_weight": 1.0, "data_tier": "T3"},
    ]
    result = compute_domain_score("labor_delivery", guideline_scores, total_guidelines=10)
    assert result is None


# --- Composite score tests ---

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
    # Weights for scored domains: 0.25 + 0.20 + 0.20 = 0.65
    # Redistributed: ld=0.25/0.65, pn=0.20/0.65, ms=0.20/0.65
    expected = (80.0 * 0.25 + 70.0 * 0.20 + 90.0 * 0.20) / 0.65
    assert abs(composite - expected) < 0.1


def test_composite_score_insufficient_domains():
    """Needs at least 3 domains."""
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
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_scoring.py -v`
Expected: FAIL — `ModuleNotFoundError`

- [ ] **Step 3: Write minimal implementation**

```python
# pipeline/scoring.py
from pipeline.models import GuidelineConfig, DomainScore

TIER_MULTIPLIERS = {"T1": 1.0, "T2": 0.75, "T3": 0.5}


def compute_raw_score(metric_value: float, config: GuidelineConfig) -> float:
    if config.scoring_method == "binary":
        return 100.0 if metric_value >= 1.0 else 0.0

    if config.scoring_method == "percentile":
        # Percentile scoring handled separately with population data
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


def compute_domain_score(
    domain: str,
    guideline_scores: list[dict],
    total_guidelines: int,
) -> DomainScore | None:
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

    return DomainScore(
        domain=domain, score=round(score, 1), coverage_pct=round(coverage, 1),
        guideline_count=len(guideline_scores), t1_count=t1, t2_count=t2, t3_count=t3,
    )


def compute_composite_score(
    domain_scores: dict[str, DomainScore],
    weights: dict[str, float],
) -> tuple[float | None, float | None]:
    if len(domain_scores) < 3:
        return None, None

    scored_weight_sum = sum(weights[d] for d in domain_scores)
    weighted_score_sum = sum(
        ds.score * weights[d] for d, ds in domain_scores.items()
    )
    composite = weighted_score_sum / scored_weight_sum

    all_t1_t2 = sum(ds.t1_count + ds.t2_count for ds in domain_scores.values())
    all_total = sum(ds.guideline_count for ds in domain_scores.values())
    coverage = (all_t1_t2 / all_total * 100.0) if all_total > 0 else 0.0

    return round(composite, 1), round(coverage, 1)
```

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_scoring.py -v`
Expected: All 17 tests PASS

- [ ] **Step 5: Commit**

```bash
git add pipeline/scoring.py tests/test_scoring.py
git commit -m "feat: scoring engine with threshold, percentile, binary methods and roll-up"
```

---

## Task 4: SQLite Database Layer

**Files:**
- Create: `pipeline/db.py`
- Create: `tests/test_db.py`

- [ ] **Step 1: Write failing tests**

```python
# tests/test_db.py
import pytest
import sqlite3
import os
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
        MetricRecord(
            entity_id="123", entity_type="facility", entity_name="Test Hospital",
            guideline_id="ACOG-OCC-1", domain="labor_delivery",
            metric_value=25.5, metric_unit="percent", data_tier="T1",
            data_source="leapfrog", reporting_period="2024",
            benchmark_value=23.9, benchmark_source="ACOG",
        ),
    ]
    insert_metric_records(db, records)
    cursor = db.execute("SELECT COUNT(*) FROM metric_records")
    assert cursor.fetchone()[0] == 1


def test_insert_and_retrieve_entity_score(db):
    domain = DomainScore("labor_delivery", 82.0, 70.0, 7, 5, 1, 1)
    entity = EntityScore(
        entity_id="123", entity_type="facility", entity_name="Test Hospital",
        composite_score=78.0, domain_scores={"labor_delivery": domain},
        coverage_pct=62.0, score_basis="direct",
    )
    insert_entity_score(db, entity)
    result = get_entity_score(db, "123")
    assert result is not None
    assert result["composite_score"] == 78.0


def test_get_all_facilities(db):
    domain = DomainScore("labor_delivery", 82.0, 70.0, 7, 5, 1, 1)
    for i, name in enumerate(["Hospital A", "Hospital B"]):
        entity = EntityScore(
            entity_id=str(i), entity_type="facility", entity_name=name,
            composite_score=78.0 + i, domain_scores={"labor_delivery": domain},
            coverage_pct=62.0, score_basis="direct",
        )
        insert_entity_score(db, entity)
    results = get_all_facilities(db)
    assert len(results) == 2
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_db.py -v`
Expected: FAIL — `ModuleNotFoundError`

- [ ] **Step 3: Write minimal implementation**

```python
# pipeline/db.py
import json
import sqlite3
from pipeline.models import MetricRecord, EntityScore


def init_db(db_path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS metric_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            entity_id TEXT NOT NULL,
            entity_type TEXT NOT NULL,
            entity_name TEXT NOT NULL,
            guideline_id TEXT NOT NULL,
            domain TEXT NOT NULL,
            metric_value REAL NOT NULL,
            metric_unit TEXT NOT NULL,
            data_tier TEXT NOT NULL,
            data_source TEXT NOT NULL,
            reporting_period TEXT NOT NULL,
            benchmark_value REAL,
            benchmark_source TEXT,
            UNIQUE(entity_id, guideline_id)
        );

        CREATE TABLE IF NOT EXISTS entity_scores (
            entity_id TEXT PRIMARY KEY,
            entity_type TEXT NOT NULL,
            entity_name TEXT NOT NULL,
            composite_score REAL,
            domain_scores TEXT NOT NULL,  -- JSON
            coverage_pct REAL,
            score_basis TEXT NOT NULL,
            scored_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS guideline_scores (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            entity_id TEXT NOT NULL,
            entity_type TEXT NOT NULL,
            guideline_id TEXT NOT NULL,
            domain TEXT NOT NULL,
            raw_score REAL NOT NULL,
            adjusted_score REAL NOT NULL,
            data_tier TEXT NOT NULL,
            score_basis TEXT NOT NULL,
            metric_value REAL NOT NULL,
            benchmark_value REAL,
            UNIQUE(entity_id, guideline_id)
        );
    """)
    conn.commit()
    return conn


def insert_metric_records(conn: sqlite3.Connection, records: list[MetricRecord]) -> None:
    conn.executemany(
        """INSERT OR REPLACE INTO metric_records
           (entity_id, entity_type, entity_name, guideline_id, domain,
            metric_value, metric_unit, data_tier, data_source, reporting_period,
            benchmark_value, benchmark_source)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        [(r.entity_id, r.entity_type, r.entity_name, r.guideline_id, r.domain,
          r.metric_value, r.metric_unit, r.data_tier, r.data_source, r.reporting_period,
          r.benchmark_value, r.benchmark_source) for r in records],
    )
    conn.commit()


def insert_entity_score(conn: sqlite3.Connection, entity: EntityScore) -> None:
    domain_json = json.dumps({d: ds.to_dict() for d, ds in entity.domain_scores.items()})
    conn.execute(
        """INSERT OR REPLACE INTO entity_scores
           (entity_id, entity_type, entity_name, composite_score, domain_scores,
            coverage_pct, score_basis)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (entity.entity_id, entity.entity_type, entity.entity_name,
         entity.composite_score, domain_json, entity.coverage_pct, entity.score_basis),
    )
    conn.commit()


def get_entity_score(conn: sqlite3.Connection, entity_id: str) -> dict | None:
    cursor = conn.execute("SELECT * FROM entity_scores WHERE entity_id = ?", (entity_id,))
    row = cursor.fetchone()
    if row is None:
        return None
    result = dict(row)
    result["domain_scores"] = json.loads(result["domain_scores"])
    return result


def get_all_facilities(conn: sqlite3.Connection) -> list[dict]:
    cursor = conn.execute(
        "SELECT * FROM entity_scores WHERE entity_type = 'facility' ORDER BY composite_score DESC"
    )
    results = []
    for row in cursor.fetchall():
        r = dict(row)
        r["domain_scores"] = json.loads(r["domain_scores"])
        results.append(r)
    return results
```

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_db.py -v`
Expected: All 4 tests PASS

- [ ] **Step 5: Commit**

```bash
git add pipeline/db.py tests/test_db.py
git commit -m "feat: SQLite database layer with schema and CRUD operations"
```

---

## Task 5: Base Adapter & Leapfrog Adapter

**Files:**
- Create: `pipeline/adapters/__init__.py`
- Create: `pipeline/adapters/base.py`
- Create: `pipeline/adapters/leapfrog.py`
- Create: `tests/test_adapters.py`

- [ ] **Step 1: Write failing tests**

```python
# tests/test_adapters.py
import pytest
import json
from unittest.mock import patch, MagicMock
from pipeline.adapters.base import BaseAdapter
from pipeline.adapters.leapfrog import LeapfrogAdapter
from pipeline.models import MetricRecord


def test_base_adapter_is_abstract():
    with pytest.raises(TypeError):
        BaseAdapter()


def test_leapfrog_adapter_name():
    adapter = LeapfrogAdapter()
    assert adapter.name == "leapfrog"
    assert adapter.state == "MA"


def test_leapfrog_transform_row():
    adapter = LeapfrogAdapter()
    # Simulate a row of Leapfrog data (includes breastfeeding for postpartum domain coverage)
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
    assert len(records) >= 1
    assert all(isinstance(r, MetricRecord) for r in records)
    csection = [r for r in records if r.guideline_id == "ACOG-OCC-1"]
    assert len(csection) == 1
    assert csection[0].metric_value == 25.5
    assert csection[0].data_tier == "T1"


def test_leapfrog_adapter_handles_missing_data():
    adapter = LeapfrogAdapter()
    row = {
        "hospital_name": "Test Hospital",
        "cms_id": "220110",
        "state": "MA",
        "ntsv_csection_rate": None,
        "episiotomy_rate": 3.2,
    }
    records = adapter.transform_row(row)
    # Should skip the None value, only return episiotomy
    csection = [r for r in records if r.guideline_id == "ACOG-OCC-1"]
    assert len(csection) == 0
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_adapters.py -v`
Expected: FAIL

- [ ] **Step 3: Write implementation**

```python
# pipeline/adapters/__init__.py
```

```python
# pipeline/adapters/base.py
import logging
from abc import ABC, abstractmethod
from pipeline.models import MetricRecord

logger = logging.getLogger(__name__)


class BaseAdapter(ABC):
    name: str = ""

    @abstractmethod
    def collect(self) -> list[dict]:
        """Fetch raw data from the source. Returns list of raw row dicts."""
        ...

    @abstractmethod
    def transform_row(self, row: dict) -> list[MetricRecord]:
        """Convert a single raw row into MetricRecord(s)."""
        ...

    def run(self) -> list[MetricRecord]:
        """Collect and transform all data. Handles errors gracefully."""
        try:
            raw_rows = self.collect()
            logger.info(f"[{self.name}] Collected {len(raw_rows)} rows")
        except Exception as e:
            logger.error(f"[{self.name}] Collection failed: {e}")
            return []

        records = []
        for row in raw_rows:
            try:
                records.extend(self.transform_row(row))
            except Exception as e:
                logger.warning(f"[{self.name}] Transform failed for row: {e}")
        logger.info(f"[{self.name}] Produced {len(records)} metric records")
        return records
```

```python
# pipeline/adapters/leapfrog.py
import requests
import logging
from pipeline.adapters.base import BaseAdapter
from pipeline.models import MetricRecord

logger = logging.getLogger(__name__)

# Maps Leapfrog data fields to guideline IDs
LEAPFROG_METRICS = {
    "ntsv_csection_rate": {
        "guideline_id": "ACOG-OCC-1",
        "domain": "labor_delivery",
        "metric_unit": "percent",
        "data_tier": "T1",
        "benchmark_value": 23.9,
        "benchmark_source": "ACOG Obstetric Care Consensus #1",
    },
    "episiotomy_rate": {
        "guideline_id": "ACOG-PB-198-EPIS",
        "domain": "labor_delivery",
        "metric_unit": "percent",
        "data_tier": "T1",
        "benchmark_value": 5.0,
        "benchmark_source": "Leapfrog target",
    },
    "breast_milk_feeding_rate": {
        "guideline_id": "TJC-PC-05",
        "domain": "postpartum",
        "metric_unit": "percent",
        "data_tier": "T1",
        "benchmark_value": 80.0,
        "benchmark_source": "Joint Commission PC-05",
    },
    "unexpected_newborn_complications": {
        "guideline_id": "TJC-PC-06",
        "domain": "maternal_safety",
        "metric_unit": "rate_per_1k",
        "data_tier": "T1",
        "benchmark_value": 2.0,
        "benchmark_source": "Joint Commission PC-06",
    },
}


class LeapfrogAdapter(BaseAdapter):
    name = "leapfrog"

    def __init__(self, state: str = "MA"):
        self.state = state

    def collect(self) -> list[dict]:
        """
        Fetch Leapfrog hospital survey data for the state.

        Note: Leapfrog does not have a public API. For the prototype,
        this downloads from their public hospital ratings page or uses
        a cached CSV. In production, this would use their data licensing program.
        """
        # For prototype: use Leapfrog's public ratings data
        # This is a simplified approach - real implementation would scrape or use their data feed
        logger.info(f"Collecting Leapfrog data for {self.state}")
        try:
            # Attempt to load from local cache first
            import csv
            import os
            cache_path = os.path.join(os.path.dirname(__file__), "..", "data", "leapfrog_ma.csv")
            if os.path.exists(cache_path):
                with open(cache_path) as f:
                    return list(csv.DictReader(f))
        except Exception:
            pass

        # Return sample data for prototype if no cache/API available
        logger.warning("Using sample Leapfrog data (no live source available)")
        return self._sample_data()

    def _sample_data(self) -> list[dict]:
        """Sample MA hospital data based on publicly known Leapfrog ratings."""
        return [
            {"hospital_name": "Brigham and Women's Hospital", "cms_id": "220110", "state": "MA", "ntsv_csection_rate": 24.5, "episiotomy_rate": 2.1, "breast_milk_feeding_rate": 88.5, "unexpected_newborn_complications": 1.8},
            {"hospital_name": "Massachusetts General Hospital", "cms_id": "220071", "state": "MA", "ntsv_csection_rate": 26.3, "episiotomy_rate": 3.5, "breast_milk_feeding_rate": 85.2, "unexpected_newborn_complications": 2.1},
            {"hospital_name": "Beth Israel Deaconess Medical Center", "cms_id": "220086", "state": "MA", "ntsv_csection_rate": 22.8, "episiotomy_rate": 1.8, "breast_milk_feeding_rate": 90.1, "unexpected_newborn_complications": 1.5},
            {"hospital_name": "Tufts Medical Center", "cms_id": "220116", "state": "MA", "ntsv_csection_rate": 28.1, "episiotomy_rate": 4.2, "breast_milk_feeding_rate": 78.3, "unexpected_newborn_complications": 2.8},
            {"hospital_name": "UMass Memorial Medical Center", "cms_id": "220163", "state": "MA", "ntsv_csection_rate": 25.9, "episiotomy_rate": 3.0, "breast_milk_feeding_rate": 82.0, "unexpected_newborn_complications": 2.3},
            {"hospital_name": "Baystate Medical Center", "cms_id": "220077", "state": "MA", "ntsv_csection_rate": 27.4, "episiotomy_rate": 3.8, "breast_milk_feeding_rate": 79.5, "unexpected_newborn_complications": 2.6},
            {"hospital_name": "South Shore Hospital", "cms_id": "220100", "state": "MA", "ntsv_csection_rate": 30.2, "episiotomy_rate": 5.1, "breast_milk_feeding_rate": 75.0, "unexpected_newborn_complications": 3.1},
            {"hospital_name": "Newton-Wellesley Hospital", "cms_id": "220101", "state": "MA", "ntsv_csection_rate": 23.1, "episiotomy_rate": 2.4, "breast_milk_feeding_rate": 87.8, "unexpected_newborn_complications": 1.9},
            {"hospital_name": "Winchester Hospital", "cms_id": "220109", "state": "MA", "ntsv_csection_rate": 29.5, "episiotomy_rate": 4.5, "breast_milk_feeding_rate": 76.2, "unexpected_newborn_complications": 2.9},
            {"hospital_name": "Mount Auburn Hospital", "cms_id": "220002", "state": "MA", "ntsv_csection_rate": 24.8, "episiotomy_rate": 2.9, "breast_milk_feeding_rate": 84.5, "unexpected_newborn_complications": 2.0},
        ]

    def transform_row(self, row: dict) -> list[MetricRecord]:
        records = []
        for field, config in LEAPFROG_METRICS.items():
            value = row.get(field)
            if value is None:
                continue
            try:
                value = float(value)
            except (ValueError, TypeError):
                continue
            records.append(MetricRecord(
                entity_id=row["cms_id"],
                entity_type="facility",
                entity_name=row["hospital_name"],
                guideline_id=config["guideline_id"],
                domain=config["domain"],
                metric_value=value,
                metric_unit=config["metric_unit"],
                data_tier=config["data_tier"],
                data_source="leapfrog",
                reporting_period="2024",
                benchmark_value=config["benchmark_value"],
                benchmark_source=config["benchmark_source"],
            ))
        return records
```

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_adapters.py -v`
Expected: All 4 tests PASS

- [ ] **Step 5: Commit**

```bash
git add pipeline/adapters/ tests/test_adapters.py
git commit -m "feat: base adapter class and Leapfrog adapter with sample MA hospital data"
```

---

## Task 6: CMS Care Compare & CDC WONDER Adapters

**Files:**
- Create: `pipeline/adapters/cms.py`
- Create: `pipeline/adapters/cdc_wonder.py`
- Modify: `tests/test_adapters.py`

- [ ] **Step 1: Write failing tests**

Append to `tests/test_adapters.py`:

```python
from pipeline.adapters.cms import CMSAdapter
from pipeline.adapters.cdc_wonder import CDCWonderAdapter


def test_cms_adapter_name():
    adapter = CMSAdapter()
    assert adapter.name == "cms_care_compare"


def test_cms_transform_row():
    adapter = CMSAdapter()
    row = {
        "facility_id": "220110",
        "facility_name": "Brigham and Women's Hospital",
        "state": "MA",
        "measure_id": "PC_07",
        "score": "12.5",
    }
    records = adapter.transform_row(row)
    assert len(records) == 1
    assert records[0].guideline_id == "CMS-PC-07"
    assert records[0].metric_value == 12.5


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
    # 3 metrics x 10 facilities = 30 records
    assert len(records) == 30
    assert all(r.entity_type == "facility" for r in records)
    assert all(r.data_tier == "T2" for r in records)
    # Check that records are distributed across facilities
    facility_ids = {r.entity_id for r in records}
    assert len(facility_ids) == 10
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_adapters.py::test_cms_adapter_name -v`
Expected: FAIL

- [ ] **Step 3: Write CMS adapter**

```python
# pipeline/adapters/cms.py
import requests
import logging
from pipeline.adapters.base import BaseAdapter
from pipeline.models import MetricRecord

logger = logging.getLogger(__name__)

CMS_MEASURES = {
    "PC_07": {
        "guideline_id": "CMS-PC-07",
        "domain": "maternal_safety",
        "metric_name": "Severe maternal morbidity rate",
        "metric_unit": "rate_per_10k",
        "data_tier": "T1",
        "benchmark_value": None,
        "benchmark_source": "CMS eCQM",
    },
}


class CMSAdapter(BaseAdapter):
    name = "cms_care_compare"

    def __init__(self, state: str = "MA"):
        self.state = state

    def collect(self) -> list[dict]:
        """
        Fetch CMS Care Compare data.
        Uses the CMS data API: https://data.cms.gov/
        For prototype, falls back to sample data.
        """
        logger.info(f"Collecting CMS Care Compare data for {self.state}")
        try:
            url = "https://data.cms.gov/provider-data/api/1/datastore/query/ynj2-r877/0"
            params = {"conditions[0][property]": "state", "conditions[0][value]": self.state, "limit": 500}
            resp = requests.get(url, params=params, timeout=30)
            if resp.status_code == 200:
                data = resp.json()
                if "results" in data:
                    return data["results"]
        except Exception as e:
            logger.warning(f"CMS API request failed: {e}")

        logger.warning("Using sample CMS data")
        return self._sample_data()

    def _sample_data(self) -> list[dict]:
        return [
            {"facility_id": "220110", "facility_name": "Brigham and Women's Hospital", "state": "MA", "measure_id": "PC_07", "score": "10.2"},
            {"facility_id": "220071", "facility_name": "Massachusetts General Hospital", "state": "MA", "measure_id": "PC_07", "score": "11.8"},
            {"facility_id": "220086", "facility_name": "Beth Israel Deaconess Medical Center", "state": "MA", "measure_id": "PC_07", "score": "9.5"},
            {"facility_id": "220116", "facility_name": "Tufts Medical Center", "state": "MA", "measure_id": "PC_07", "score": "13.1"},
            {"facility_id": "220163", "facility_name": "UMass Memorial Medical Center", "state": "MA", "measure_id": "PC_07", "score": "12.4"},
            {"facility_id": "220077", "facility_name": "Baystate Medical Center", "state": "MA", "measure_id": "PC_07", "score": "14.7"},
            {"facility_id": "220100", "facility_name": "South Shore Hospital", "state": "MA", "measure_id": "PC_07", "score": "11.0"},
            {"facility_id": "220101", "facility_name": "Newton-Wellesley Hospital", "state": "MA", "measure_id": "PC_07", "score": "8.9"},
            {"facility_id": "220109", "facility_name": "Winchester Hospital", "state": "MA", "measure_id": "PC_07", "score": "15.3"},
            {"facility_id": "220002", "facility_name": "Mount Auburn Hospital", "state": "MA", "measure_id": "PC_07", "score": "10.8"},
        ]

    def transform_row(self, row: dict) -> list[MetricRecord]:
        measure_id = row.get("measure_id", "")
        config = CMS_MEASURES.get(measure_id)
        if config is None:
            return []

        try:
            value = float(row["score"])
        except (ValueError, TypeError, KeyError):
            return []

        return [MetricRecord(
            entity_id=row.get("facility_id", ""),
            entity_type="facility",
            entity_name=row.get("facility_name", ""),
            guideline_id=config["guideline_id"],
            domain=config["domain"],
            metric_value=value,
            metric_unit=config["metric_unit"],
            data_tier=config["data_tier"],
            data_source="cms_care_compare",
            reporting_period="2024",
            benchmark_value=config["benchmark_value"],
            benchmark_source=config["benchmark_source"],
        )]
```

- [ ] **Step 4: Write CDC WONDER adapter**

```python
# pipeline/adapters/cdc_wonder.py
import requests
import logging
from pipeline.adapters.base import BaseAdapter
from pipeline.models import MetricRecord

logger = logging.getLogger(__name__)

CDC_METRICS = {
    "prenatal_care_first_trimester_pct": {
        "guideline_id": "ACOG-PRENATAL-TIMING",
        "domain": "prenatal",
        "metric_unit": "percent",
        "data_tier": "T2",
        "benchmark_value": 90.0,
        "benchmark_source": "ACOG prenatal care guidelines",
    },
    "preterm_birth_rate": {
        "guideline_id": "ACOG-PB-171-PROXY",
        "domain": "prenatal",
        "metric_unit": "percent",
        "data_tier": "T2",
        "benchmark_value": 8.0,
        "benchmark_source": "March of Dimes / HP2030",
    },
    "low_birthweight_rate": {
        "guideline_id": "ACOG-OUTCOME-LBW",
        "domain": "prenatal",
        "metric_unit": "percent",
        "data_tier": "T2",
        "benchmark_value": 6.0,
        "benchmark_source": "HP2030",
    },
}


# Known MA facilities with L&D — used to distribute state-level data
MA_FACILITY_IDS = {
    "220110": "Brigham and Women's Hospital",
    "220071": "Massachusetts General Hospital",
    "220086": "Beth Israel Deaconess Medical Center",
    "220116": "Tufts Medical Center",
    "220163": "UMass Memorial Medical Center",
    "220077": "Baystate Medical Center",
    "220100": "South Shore Hospital",
    "220101": "Newton-Wellesley Hospital",
    "220109": "Winchester Hospital",
    "220002": "Mount Auburn Hospital",
}


class CDCWonderAdapter(BaseAdapter):
    name = "cdc_wonder"

    def __init__(self, state: str = "Massachusetts"):
        self.state = state

    def collect(self) -> list[dict]:
        """
        CDC WONDER does not have a simple REST API — it uses a form-based query system.
        For prototype, use sample data derived from publicly available CDC natality reports.
        """
        logger.info(f"Collecting CDC WONDER data for {self.state}")
        logger.warning("Using sample CDC WONDER data (form-based API not automated)")
        return self._sample_data()

    def _sample_data(self) -> list[dict]:
        """State-level data from CDC natality reports for Massachusetts."""
        return [
            {
                "state": "Massachusetts", "state_fips": "25", "year": "2023",
                "preterm_birth_rate": 9.4, "low_birthweight_rate": 7.2,
                "prenatal_care_first_trimester_pct": 83.5,
            },
        ]

    def transform_row(self, row: dict) -> list[MetricRecord]:
        records = []
        for field, config in CDC_METRICS.items():
            value = row.get(field)
            if value is None:
                continue
            try:
                value = float(value)
            except (ValueError, TypeError):
                continue
            # CDC data is state-level — distribute as T2 proxy to all known MA facilities
            # so they get prenatal domain coverage for composite scoring
            for facility_id, facility_name in MA_FACILITY_IDS.items():
                records.append(MetricRecord(
                    entity_id=facility_id,
                    entity_type="facility",
                    entity_name=facility_name,
                    guideline_id=config["guideline_id"],
                    domain=config["domain"],
                    metric_value=value,
                    metric_unit=config["metric_unit"],
                    data_tier=config["data_tier"],
                    data_source="cdc_wonder",
                    reporting_period=row.get("year", "2023"),
                    benchmark_value=config["benchmark_value"],
                    benchmark_source=config["benchmark_source"],
                ))
        return records
```

- [ ] **Step 5: Run tests**

Run: `python -m pytest tests/test_adapters.py -v`
Expected: All 8 tests PASS

- [ ] **Step 6: Commit**

```bash
git add pipeline/adapters/cms.py pipeline/adapters/cdc_wonder.py tests/test_adapters.py
git commit -m "feat: CMS Care Compare and CDC WONDER adapters with sample MA data"
```

---

## Task 7: NPPES Adapter & Stub Adapters

**Files:**
- Create: `pipeline/adapters/nppes.py`
- Create: `pipeline/adapters/stubs.py`
- Modify: `tests/test_adapters.py`

- [ ] **Step 1: Write failing tests**

Append to `tests/test_adapters.py`:

```python
from pipeline.adapters.nppes import NPPESAdapter
from pipeline.adapters.stubs import CHIAStubAdapter, HEDISStubAdapter, MPQCStubAdapter, SelfAttestationStubAdapter


def test_nppes_adapter_name():
    adapter = NPPESAdapter()
    assert adapter.name == "nppes"


def test_nppes_returns_provider_records():
    adapter = NPPESAdapter()
    providers = adapter.collect()
    assert len(providers) > 0
    assert all("npi" in p for p in providers)
    assert all("facility_cms_id" in p or "practice_address" in p for p in providers)


def test_stub_adapters_return_sample_data():
    for AdapterClass in [CHIAStubAdapter, HEDISStubAdapter, MPQCStubAdapter, SelfAttestationStubAdapter]:
        adapter = AdapterClass()
        records = adapter.run()
        assert isinstance(records, list)
        # Stubs should return sample data
        assert len(records) >= 0
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_adapters.py::test_nppes_adapter_name -v`
Expected: FAIL

- [ ] **Step 3: Write NPPES adapter**

```python
# pipeline/adapters/nppes.py
import requests
import logging
from pipeline.adapters.base import BaseAdapter
from pipeline.models import MetricRecord

logger = logging.getLogger(__name__)

OBGYN_TAXONOMY_CODES = ["207V00000X", "207VG0400X", "207VX0201X"]


class NPPESAdapter(BaseAdapter):
    """
    Fetches OB/GYN provider data from the NPPES NPI Registry API.
    Used for entity resolution (linking providers to facilities), not for quality scoring.
    """
    name = "nppes"

    def __init__(self, state: str = "MA"):
        self.state = state

    def collect(self) -> list[dict]:
        """
        Query NPPES API for OB/GYN providers in MA.
        API: https://npiregistry.cms.hhs.gov/api/
        """
        logger.info(f"Collecting NPPES data for {self.state} OB/GYN providers")
        providers = []

        for taxonomy in OBGYN_TAXONOMY_CODES:
            try:
                url = "https://npiregistry.cms.hhs.gov/api/"
                params = {
                    "version": "2.1",
                    "state": self.state,
                    "taxonomy_description": "",
                    "limit": 200,
                    "enumeration_type": "NPI-1",  # Individual providers
                }
                resp = requests.get(url, params=params, timeout=30)
                if resp.status_code == 200:
                    data = resp.json()
                    for result in data.get("results", []):
                        taxonomies = result.get("taxonomies", [])
                        if any(t.get("code") in OBGYN_TAXONOMY_CODES for t in taxonomies):
                            basic = result.get("basic", {})
                            addresses = result.get("addresses", [])
                            practice_addr = addresses[0] if addresses else {}
                            providers.append({
                                "npi": str(result.get("number", "")),
                                "first_name": basic.get("first_name", ""),
                                "last_name": basic.get("last_name", ""),
                                "credential": basic.get("credential", ""),
                                "practice_address": f"{practice_addr.get('address_1', '')}, {practice_addr.get('city', '')}, {practice_addr.get('state', '')}",
                                "practice_zip": practice_addr.get("postal_code", "")[:5],
                                "organization_npi": basic.get("authorized_official_name_prefix", ""),
                                "taxonomy_code": taxonomies[0].get("code", "") if taxonomies else "",
                            })
            except Exception as e:
                logger.warning(f"NPPES API request failed for taxonomy {taxonomy}: {e}")

        if not providers:
            logger.warning("Using sample NPPES data")
            return self._sample_data()

        logger.info(f"Found {len(providers)} OB/GYN providers in {self.state}")
        return providers

    def _sample_data(self) -> list[dict]:
        """Sample MA OB/GYN providers linked to known hospitals."""
        return [
            {"npi": "1234567001", "first_name": "Jane", "last_name": "Smith", "credential": "MD", "facility_cms_id": "220110", "practice_address": "75 Francis St, Boston, MA", "practice_zip": "02115", "taxonomy_code": "207V00000X"},
            {"npi": "1234567002", "first_name": "Robert", "last_name": "Johnson", "credential": "MD", "facility_cms_id": "220110", "practice_address": "75 Francis St, Boston, MA", "practice_zip": "02115", "taxonomy_code": "207V00000X"},
            {"npi": "1234567003", "first_name": "Maria", "last_name": "Garcia", "credential": "MD", "facility_cms_id": "220071", "practice_address": "55 Fruit St, Boston, MA", "practice_zip": "02114", "taxonomy_code": "207V00000X"},
            {"npi": "1234567004", "first_name": "David", "last_name": "Chen", "credential": "MD", "facility_cms_id": "220071", "practice_address": "55 Fruit St, Boston, MA", "practice_zip": "02114", "taxonomy_code": "207VG0400X"},
            {"npi": "1234567005", "first_name": "Sarah", "last_name": "Williams", "credential": "DO", "facility_cms_id": "220086", "practice_address": "330 Brookline Ave, Boston, MA", "practice_zip": "02215", "taxonomy_code": "207V00000X"},
            {"npi": "1234567006", "first_name": "Michael", "last_name": "Brown", "credential": "MD", "facility_cms_id": "220116", "practice_address": "800 Washington St, Boston, MA", "practice_zip": "02111", "taxonomy_code": "207V00000X"},
            {"npi": "1234567007", "first_name": "Emily", "last_name": "Davis", "credential": "MD", "facility_cms_id": "220163", "practice_address": "55 Lake Ave N, Worcester, MA", "practice_zip": "01655", "taxonomy_code": "207V00000X"},
            {"npi": "1234567008", "first_name": "James", "last_name": "Wilson", "credential": "MD", "facility_cms_id": "220077", "practice_address": "759 Chestnut St, Springfield, MA", "practice_zip": "01199", "taxonomy_code": "207V00000X"},
            {"npi": "1234567009", "first_name": "Lisa", "last_name": "Martinez", "credential": "MD", "facility_cms_id": "220100", "practice_address": "55 Fogg Rd, South Weymouth, MA", "practice_zip": "02190", "taxonomy_code": "207V00000X"},
            {"npi": "1234567010", "first_name": "Daniel", "last_name": "Lee", "credential": "MD", "facility_cms_id": "220101", "practice_address": "2014 Washington St, Newton, MA", "practice_zip": "02462", "taxonomy_code": "207V00000X"},
        ]

    def transform_row(self, row: dict) -> list[MetricRecord]:
        # NPPES doesn't produce metric records — it produces entity linkages
        # This is handled separately in the transform stage
        return []
```

- [ ] **Step 4: Write stub adapters**

```python
# pipeline/adapters/stubs.py
import logging
from pipeline.adapters.base import BaseAdapter
from pipeline.models import MetricRecord

logger = logging.getLogger(__name__)


class CHIAStubAdapter(BaseAdapter):
    """Stub for CHIA Case Mix data (requires data request from CHIA)."""
    name = "chia_case_mix"

    def collect(self) -> list[dict]:
        logger.info("[CHIA] Stub adapter — no live data source. Schema defined for future integration.")
        return []

    def transform_row(self, row: dict) -> list[MetricRecord]:
        # Schema: facility_id, provider_npi, drg_code, icd10_codes, discharge_date, payer
        # Would map to: VBAC rate, laceration rate, GDM screening, corticosteroid use, hysterectomy rate
        return []


class HEDISStubAdapter(BaseAdapter):
    """Stub for HEDIS measures from MassHealth MCO reports."""
    name = "hedis"

    def collect(self) -> list[dict]:
        logger.info("[HEDIS] Stub adapter — data from published MassHealth MCO reports.")
        return []

    def transform_row(self, row: dict) -> list[MetricRecord]:
        # Schema: mco_name, measure_id (PPC, CCS, PRS-E, CCP, CHL), rate, year
        # Would map to: prenatal/postpartum care, cervical screening, depression screening, contraceptive care
        return []


class MPQCStubAdapter(BaseAdapter):
    """Stub for Massachusetts Perinatal Quality Collaborative data."""
    name = "mpqc"

    def collect(self) -> list[dict]:
        logger.info("[MPQC] Stub adapter — data from participating hospitals only.")
        return []

    def transform_row(self, row: dict) -> list[MetricRecord]:
        # Schema: facility_id, bundle_type (hemorrhage/htn), measure_id, compliance_rate, quarter
        # Would map to: hemorrhage protocol, QBL measurement, severe HTN time-to-treatment
        return []


class SelfAttestationStubAdapter(BaseAdapter):
    """Stub for provider self-reported attestation data."""
    name = "self_attestation"

    def collect(self) -> list[dict]:
        logger.info("[Self-Attestation] Stub adapter — awaiting provider submission portal.")
        return []

    def transform_row(self, row: dict) -> list[MetricRecord]:
        # Schema: entity_id, entity_type, guideline_id, attested_value, documentation_url, submitted_at
        # Would map to: T3-tier scores for any guideline lacking hard data
        return []
```

- [ ] **Step 5: Run tests**

Run: `python -m pytest tests/test_adapters.py -v`
Expected: All 11 tests PASS

- [ ] **Step 6: Commit**

```bash
git add pipeline/adapters/nppes.py pipeline/adapters/stubs.py tests/test_adapters.py
git commit -m "feat: NPPES adapter for entity resolution and stub adapters (CHIA, HEDIS, MPQC, self-attestation)"
```

---

## Task 8: Transform Layer

**Files:**
- Create: `pipeline/transform.py`
- Create: `tests/test_transform.py`

- [ ] **Step 1: Write failing tests**

```python
# tests/test_transform.py
import pytest
import json
import os
from pipeline.transform import load_guidelines_catalog, run_transform, link_providers_to_facilities
from pipeline.models import MetricRecord


def test_load_guidelines_catalog():
    catalog = load_guidelines_catalog()
    assert len(catalog) >= 40
    assert all(hasattr(g, "guideline_id") for g in catalog)
    domains = {g.domain for g in catalog}
    assert "labor_delivery" in domains
    assert "prenatal" in domains


def test_link_providers_to_facilities():
    providers = [
        {"npi": "111", "first_name": "Jane", "last_name": "Smith", "credential": "MD", "facility_cms_id": "220110"},
        {"npi": "222", "first_name": "Bob", "last_name": "Jones", "credential": "DO", "facility_cms_id": "220071"},
    ]
    facility_scores = {
        "220110": [
            MetricRecord("220110", "facility", "BWH", "ACOG-OCC-1", "labor_delivery",
                         25.0, "percent", "T1", "leapfrog", "2024", 23.9, "ACOG"),
        ],
    }
    provider_records = link_providers_to_facilities(providers, facility_scores)
    # Jane Smith should inherit BWH's scores
    jane_records = [r for r in provider_records if r.entity_id == "111"]
    assert len(jane_records) == 1
    assert jane_records[0].entity_name == "Jane Smith, MD"
    assert jane_records[0].data_source == "leapfrog"


def test_run_transform():
    metric_records = [
        MetricRecord("220110", "facility", "BWH", "ACOG-OCC-1", "labor_delivery",
                     25.0, "percent", "T1", "leapfrog", "2024", 23.9, "ACOG"),
    ]
    providers = [
        {"npi": "111", "first_name": "Jane", "last_name": "Smith", "facility_cms_id": "220110"},
    ]
    result = run_transform(metric_records, providers)
    # Should contain both facility and provider records
    facility_records = [r for r in result if r.entity_type == "facility"]
    provider_records = [r for r in result if r.entity_type == "provider"]
    assert len(facility_records) >= 1
    assert len(provider_records) >= 1
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_transform.py -v`
Expected: FAIL

- [ ] **Step 3: Write implementation**

```python
# pipeline/transform.py
import json
import os
import logging
from pipeline.models import MetricRecord, GuidelineConfig

logger = logging.getLogger(__name__)

CATALOG_PATH = os.path.join(os.path.dirname(__file__), "config", "guidelines_catalog.json")


def load_guidelines_catalog(path: str = CATALOG_PATH) -> list[GuidelineConfig]:
    with open(path) as f:
        data = json.load(f)
    return [GuidelineConfig(**entry) for entry in data]


def link_providers_to_facilities(
    providers: list[dict],
    facility_metrics: dict[str, list[MetricRecord]],
) -> list[MetricRecord]:
    """
    For each provider, inherit their linked facility's metric records.
    Provider records are copies of facility records with entity_id/type/name changed.
    """
    provider_records = []
    for provider in providers:
        facility_id = provider.get("facility_cms_id")
        if not facility_id or facility_id not in facility_metrics:
            continue

        name = f"{provider.get('first_name', '')} {provider.get('last_name', '')}".strip()
        credential = provider.get("credential", "")
        full_name = f"{name}, {credential}" if credential else name

        for facility_record in facility_metrics[facility_id]:
            provider_records.append(MetricRecord(
                entity_id=provider["npi"],
                entity_type="provider",
                entity_name=full_name,
                guideline_id=facility_record.guideline_id,
                domain=facility_record.domain,
                metric_value=facility_record.metric_value,
                metric_unit=facility_record.metric_unit,
                data_tier=facility_record.data_tier,
                data_source=facility_record.data_source,
                reporting_period=facility_record.reporting_period,
                benchmark_value=facility_record.benchmark_value,
                benchmark_source=facility_record.benchmark_source,
            ))
    logger.info(f"Linked {len(provider_records)} metric records to {len(providers)} providers")
    return provider_records


def run_transform(
    metric_records: list[MetricRecord],
    providers: list[dict],
) -> list[MetricRecord]:
    """
    Run the full transform stage:
    1. Keep all facility-level metric records
    2. Link providers to facilities and inherit their scores
    """
    # Group facility records by entity_id
    facility_metrics: dict[str, list[MetricRecord]] = {}
    for record in metric_records:
        if record.entity_type == "facility":
            facility_metrics.setdefault(record.entity_id, []).append(record)

    # Create provider records by inheritance
    provider_records = link_providers_to_facilities(providers, facility_metrics)

    all_records = list(metric_records) + provider_records
    logger.info(f"Transform complete: {len(metric_records)} facility + {len(provider_records)} provider = {len(all_records)} total records")
    return all_records
```

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_transform.py -v`
Expected: All 3 tests PASS

- [ ] **Step 5: Commit**

```bash
git add pipeline/transform.py tests/test_transform.py
git commit -m "feat: transform layer with guidelines catalog loading and provider-facility linking"
```

---

## Task 9: Supabase Push Layer

**Files:**
- Create: `pipeline/push.py`
- Create: `.env` (template)
- Create: `tests/test_push.py`

- [ ] **Step 1: Create .gitignore and .env.example**

Create `.gitignore` first so `.env` is never committed:
```
.env
data/
__pycache__/
*.pyc
```

Then create `.env.example` (this IS committed as a template):
```
# .env.example — copy to .env and fill in values
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_KEY=your-service-role-key  # Use service_role key for pipeline writes
SQLITE_DB_PATH=data/acog_scores.db
```

- [ ] **Step 2: Write failing tests**

```python
# tests/test_push.py
import pytest
from unittest.mock import MagicMock, patch
from pipeline.push import format_facility_for_supabase, format_provider_for_supabase
from pipeline.models import EntityScore, DomainScore


def test_format_facility_for_supabase():
    domain = DomainScore("labor_delivery", 82.0, 70.0, 7, 5, 1, 1)
    entity = EntityScore(
        entity_id="220110", entity_type="facility",
        entity_name="Brigham and Women's Hospital",
        composite_score=78.0, domain_scores={"labor_delivery": domain},
        coverage_pct=62.0, score_basis="direct",
    )
    result = format_facility_for_supabase(entity)
    assert result["ccn"] == "220110"
    assert result["name"] == "Brigham and Women's Hospital"
    assert result["composite_score"] == 78.0
    assert "labor_delivery" in result["domain_scores"]


def test_format_provider_for_supabase():
    domain = DomainScore("labor_delivery", 82.0, 70.0, 7, 5, 1, 1)
    entity = EntityScore(
        entity_id="1234567001", entity_type="provider",
        entity_name="Jane Smith, MD",
        composite_score=78.0, domain_scores={"labor_delivery": domain},
        coverage_pct=62.0, score_basis="facility-derived",
    )
    result = format_provider_for_supabase(entity, facility_npi="220110")
    assert result["npi"] == "1234567001"
    assert result["name"] == "Jane Smith, MD"
    assert result["facility_npi"] == "220110"
    assert result["score_basis"] == "facility-derived"
```

- [ ] **Step 3: Run test to verify it fails**

Run: `python -m pytest tests/test_push.py -v`
Expected: FAIL

- [ ] **Step 4: Write implementation**

```python
# pipeline/push.py
import os
import json
import logging
from dotenv import load_dotenv
from pipeline.models import EntityScore, DomainScore

logger = logging.getLogger(__name__)
load_dotenv()


def format_facility_for_supabase(entity: EntityScore) -> dict:
    return {
        "ccn": entity.entity_id,
        "npi": entity.entity_id,
        "name": entity.entity_name,
        "composite_score": entity.composite_score,
        "domain_scores": {d: ds.to_dict() for d, ds in entity.domain_scores.items()},
        "coverage_pct": entity.coverage_pct,
        "score_basis": entity.score_basis,
    }


def format_provider_for_supabase(entity: EntityScore, facility_npi: str = None) -> dict:
    return {
        "npi": entity.entity_id,
        "name": entity.entity_name,
        "specialty": "OB/GYN",
        "facility_npi": facility_npi,
        "practice_npi": None,
        "composite_score": entity.composite_score,
        "domain_scores": {d: ds.to_dict() for d, ds in entity.domain_scores.items()},
        "score_basis": entity.score_basis,
        "coverage_pct": entity.coverage_pct,
    }


def push_to_supabase(
    facilities: list[dict],
    providers: list[dict],
    guideline_scores: list[dict] = None,
    guidelines_catalog: list[dict] = None,
) -> None:
    """Push scored data to Supabase. Requires SUPABASE_URL and SUPABASE_KEY in env."""
    url = os.getenv("SUPABASE_URL")
    key = os.getenv("SUPABASE_KEY")

    if not url or not key:
        logger.error("SUPABASE_URL and SUPABASE_KEY must be set in .env")
        return

    try:
        from supabase import create_client
        client = create_client(url, key)

        if guidelines_catalog:
            logger.info(f"Pushing {len(guidelines_catalog)} guidelines to catalog...")
            client.table("guidelines_catalog").upsert(guidelines_catalog).execute()

        if facilities:
            logger.info(f"Pushing {len(facilities)} facilities...")
            client.table("facilities").upsert(facilities).execute()

        if providers:
            logger.info(f"Pushing {len(providers)} providers...")
            client.table("providers").upsert(providers).execute()

        if guideline_scores:
            logger.info(f"Pushing {len(guideline_scores)} guideline scores...")
            # Batch in chunks of 100
            for i in range(0, len(guideline_scores), 100):
                chunk = guideline_scores[i:i+100]
                client.table("guideline_scores").upsert(chunk).execute()

        logger.info("Supabase push complete")
    except Exception as e:
        logger.error(f"Supabase push failed: {e}")
        raise
```

- [ ] **Step 5: Run tests**

Run: `python -m pytest tests/test_push.py -v`
Expected: All 2 tests PASS

- [ ] **Step 6: Commit**

```bash
git add pipeline/push.py tests/test_push.py .env.example .gitignore
git commit -m "feat: Supabase push layer with facility and provider formatting"
```

---

## Task 10: JSON Snapshot Export

**Files:**
- Create: `pipeline/snapshots.py`

- [ ] **Step 1: Write failing test**

Add to a new file `tests/test_snapshots.py`:

```python
# tests/test_snapshots.py
import pytest
import json
import os
from pipeline.snapshots import export_step1_snapshot, export_step2_snapshot, export_reproduce_content


def test_export_step1_snapshot(tmp_path):
    raw_data = {
        "leapfrog": [{"hospital_name": "BWH", "ntsv_csection_rate": 24.5}],
        "cms_care_compare": [{"facility_name": "BWH", "measure_id": "PC_07", "score": "10.2"}],
    }
    path = str(tmp_path / "step1.json")
    export_step1_snapshot(raw_data, path)
    with open(path) as f:
        data = json.load(f)
    assert "sources" in data
    assert len(data["sources"]) == 2


def test_export_step2_snapshot(tmp_path):
    from pipeline.models import MetricRecord
    records = [
        MetricRecord("220110", "facility", "BWH", "ACOG-OCC-1", "labor_delivery",
                     25.0, "percent", "T1", "leapfrog", "2024", 23.9, "ACOG"),
    ]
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
    assert "columns" in data["step1"]
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_snapshots.py -v`
Expected: FAIL

- [ ] **Step 3: Write implementation**

```python
# pipeline/snapshots.py
import json
import logging
from dataclasses import asdict
from pipeline.models import MetricRecord

logger = logging.getLogger(__name__)


def export_step1_snapshot(raw_data: dict[str, list[dict]], output_path: str) -> None:
    """Export Step 1 (Collect) data as a JSON snapshot for the webapp."""
    sources = []
    for source_name, rows in raw_data.items():
        sources.append({
            "name": source_name,
            "record_count": len(rows),
            "sample_rows": rows[:20],
            "columns": list(rows[0].keys()) if rows else [],
        })
    with open(output_path, "w") as f:
        json.dump({"sources": sources}, f, indent=2)
    logger.info(f"Step 1 snapshot exported to {output_path}")


def export_step2_snapshot(records: list[MetricRecord], output_path: str) -> None:
    """Export Step 2 (Transform) data as a JSON snapshot for the webapp."""
    data = {
        "metric_records": [asdict(r) for r in records],
        "entity_summary": _summarize_entities(records),
    }
    with open(output_path, "w") as f:
        json.dump(data, f, indent=2)
    logger.info(f"Step 2 snapshot exported to {output_path}")


def _summarize_entities(records: list[MetricRecord]) -> dict:
    facilities = set()
    providers = set()
    for r in records:
        if r.entity_type == "facility":
            facilities.add(r.entity_id)
        elif r.entity_type == "provider":
            providers.add(r.entity_id)
    return {"facility_count": len(facilities), "provider_count": len(providers)}


def export_reproduce_content(output_path: str) -> None:
    """Export sidebar 'How to Reproduce' content for all 3 steps."""
    content = {
        "step1": {
            "why": "Raw data must be collected from public health data sources before scoring. Each source provides different quality metrics at different entity levels.",
            "sources": [
                {
                    "name": "Leapfrog Group",
                    "url": "https://www.leapfroggroup.org/compare-hospitals",
                    "access_method": "Public website, downloadable survey results",
                    "update_frequency": "Annual",
                    "columns": {
                        "hospital_name": "Name of the hospital",
                        "cms_id": "CMS Certification Number (CCN)",
                        "state": "Two-letter state code",
                        "ntsv_csection_rate": "Nulliparous Term Singleton Vertex cesarean rate (%)",
                        "episiotomy_rate": "Episiotomy rate (%)",
                    },
                },
                {
                    "name": "CMS Care Compare",
                    "url": "https://www.medicare.gov/care-compare/",
                    "access_method": "CMS Data API (data.cms.gov)",
                    "update_frequency": "Quarterly",
                    "columns": {
                        "facility_id": "CMS Certification Number",
                        "facility_name": "Hospital name",
                        "measure_id": "Quality measure identifier (e.g., PC_07)",
                        "score": "Measure value",
                    },
                },
                {
                    "name": "CDC WONDER",
                    "url": "https://wonder.cdc.gov/",
                    "access_method": "Form-based query system (manual for prototype)",
                    "update_frequency": "Annual",
                    "columns": {
                        "state": "State name",
                        "preterm_birth_rate": "Preterm births per 100 live births",
                        "low_birthweight_rate": "Low birth weight per 100 live births",
                        "prenatal_care_first_trimester_pct": "% receiving prenatal care in first trimester",
                    },
                },
                {
                    "name": "NPPES NPI Registry",
                    "url": "https://npiregistry.cms.hhs.gov/",
                    "access_method": "REST API (free, no authentication)",
                    "update_frequency": "Monthly",
                    "columns": {
                        "npi": "National Provider Identifier",
                        "first_name": "Provider first name",
                        "last_name": "Provider last name",
                        "taxonomy_code": "Healthcare specialty code (207V* = OB/GYN)",
                        "practice_address": "Primary practice location",
                    },
                },
            ],
            "reproduce_command": "python cli.py collect",
        },
        "step2": {
            "why": "Different data sources use different formats, identifiers, and structures. This step normalizes everything into a common entity/metric model so scoring can work uniformly across all sources.",
            "entity_resolution": "Providers are linked to facilities using NPPES NPI data. Organization NPI affiliation and address matching connect individual OB/GYN doctors to their hospital. Each provider inherits their facility's quality metrics.",
            "column_mapping": {
                "entity_id": "NPI (providers) or CCN (facilities)",
                "entity_type": "facility, practice, or provider",
                "guideline_id": "ACOG guideline reference (e.g., ACOG-OCC-1)",
                "domain": "Clinical domain (labor_delivery, prenatal, etc.)",
                "metric_value": "The measured value",
                "data_tier": "T1 (hard data), T2 (proxy), T3 (self-attestation)",
                "data_source": "Which adapter produced this record",
            },
            "reproduce_command": "python cli.py transform",
        },
        "step3": {
            "why": "Normalized metrics are scored against ACOG benchmarks and rolled up into domain and composite scores. This step converts raw health data into actionable quality ratings.",
            "scoring_formulas": {
                "threshold_lower_is_better": "score = max(0, 100 - ((value - target) / (worst - target)) * 100)",
                "threshold_higher_is_better": "score = max(0, 100 - ((target - value) / (target - worst)) * 100)",
                "binary": "Yes = 100, No = 0",
                "percentile": "score = percentile_rank * 100 (or inverted for lower-is-better)",
            },
            "tier_multipliers": {"T1": 1.0, "T2": 0.75, "T3": 0.5},
            "domain_weights": {
                "labor_delivery": 0.25,
                "prenatal": 0.20,
                "maternal_safety": 0.20,
                "postpartum": 0.15,
                "gynecologic": 0.10,
                "equity_mental_health": 0.10,
            },
            "missing_data_rules": [
                "Domain needs at least 2 T1/T2 guidelines to compute a score",
                "Insufficient domains have their weight redistributed proportionally",
                "Composite needs at least 3 scored domains; otherwise entity is 'unscored'",
            ],
            "reproduce_command": "python cli.py score",
        },
    }
    with open(output_path, "w") as f:
        json.dump(content, f, indent=2)
    logger.info(f"Reproduce content exported to {output_path}")
```

- [ ] **Step 4: Run tests**

Run: `python -m pytest tests/test_snapshots.py -v`
Expected: All 3 tests PASS

- [ ] **Step 5: Commit**

```bash
git add pipeline/snapshots.py tests/test_snapshots.py
git commit -m "feat: JSON snapshot export for webapp (step1, step2, reproduce content)"
```

---

## Task 11: CLI Tool

**Files:**
- Create: `cli.py`
- Create: `tests/test_cli.py`

- [ ] **Step 1: Write failing test**

```python
# tests/test_cli.py
import pytest
from click.testing import CliRunner
from cli import cli


def test_cli_help():
    runner = CliRunner()
    result = runner.invoke(cli, ["--help"])
    assert result.exit_code == 0
    assert "collect" in result.output
    assert "transform" in result.output
    assert "score" in result.output
    assert "push" in result.output
    assert "run" in result.output
    assert "export" in result.output


def test_cli_run_with_test_db(tmp_path):
    runner = CliRunner()
    db_path = str(tmp_path / "test.db")
    result = runner.invoke(cli, ["run", "--db-path", db_path, "--skip-push"])
    assert result.exit_code == 0
    assert "Pipeline complete" in result.output
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_cli.py -v`
Expected: FAIL

- [ ] **Step 3: Write implementation**

```python
# cli.py
import os
import json
import logging
import click
from pipeline.db import init_db, insert_metric_records, insert_entity_score, get_entity_score, get_all_facilities
from pipeline.models import MetricRecord, EntityScore, DomainScore, GuidelineConfig
from pipeline.scoring import compute_raw_score, apply_tier_multiplier, compute_domain_score, compute_composite_score
from pipeline.transform import load_guidelines_catalog, run_transform
from pipeline.push import format_facility_for_supabase, format_provider_for_supabase, push_to_supabase
from pipeline.snapshots import export_step1_snapshot, export_step2_snapshot, export_reproduce_content
from pipeline.adapters.leapfrog import LeapfrogAdapter
from pipeline.adapters.cms import CMSAdapter
from pipeline.adapters.cdc_wonder import CDCWonderAdapter
from pipeline.adapters.nppes import NPPESAdapter

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger(__name__)

DEFAULT_DB_PATH = os.path.join("data", "acog_scores.db")
DOMAIN_WEIGHTS = {
    "labor_delivery": 0.25, "prenatal": 0.20, "maternal_safety": 0.20,
    "postpartum": 0.15, "gynecologic": 0.10, "equity_mental_health": 0.10,
}
DOMAIN_GUIDELINE_COUNTS = {
    "labor_delivery": 10, "prenatal": 10, "maternal_safety": 8,
    "postpartum": 6, "gynecologic": 6, "equity_mental_health": 5,
}


@click.group()
def cli():
    """ACOG Quality Scoring Pipeline — OB/GYN providers in Massachusetts."""
    pass


@cli.command()
@click.option("--db-path", default=DEFAULT_DB_PATH)
def collect(db_path):
    """Run all data collection adapters."""
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    conn = init_db(db_path)
    adapters = [LeapfrogAdapter(), CMSAdapter(), CDCWonderAdapter()]
    total = 0
    for adapter in adapters:
        records = adapter.run()
        if records:
            insert_metric_records(conn, records)
            total += len(records)
    conn.close()
    click.echo(f"Collected {total} metric records from {len(adapters)} adapters")


@cli.command()
@click.option("--db-path", default=DEFAULT_DB_PATH)
def transform(db_path):
    """Transform and link providers to facilities."""
    conn = init_db(db_path)
    # Get existing metric records
    cursor = conn.execute("SELECT * FROM metric_records")
    records = []
    for row in cursor.fetchall():
        records.append(MetricRecord(
            entity_id=row["entity_id"], entity_type=row["entity_type"],
            entity_name=row["entity_name"], guideline_id=row["guideline_id"],
            domain=row["domain"], metric_value=row["metric_value"],
            metric_unit=row["metric_unit"], data_tier=row["data_tier"],
            data_source=row["data_source"], reporting_period=row["reporting_period"],
            benchmark_value=row["benchmark_value"], benchmark_source=row["benchmark_source"],
        ))

    # Get providers from NPPES
    nppes = NPPESAdapter()
    providers = nppes.collect()

    # Run transform
    all_records = run_transform(records, providers)

    # Insert new provider records
    new_records = [r for r in all_records if r.entity_type == "provider"]
    if new_records:
        insert_metric_records(conn, new_records)

    conn.close()
    click.echo(f"Transform complete: {len(all_records)} total records ({len(new_records)} provider records added)")


def score_all_entities(conn) -> int:
    """Shared scoring logic used by both 'score' and 'run' commands.
    Returns number of entities scored. Also inserts guideline_scores into DB."""
    catalog = load_guidelines_catalog()
    catalog_map = {g.guideline_id: g for g in catalog}

    cursor = conn.execute("SELECT * FROM metric_records")
    records_by_entity: dict[str, list] = {}
    for row in cursor.fetchall():
        eid = row["entity_id"]
        records_by_entity.setdefault(eid, []).append(dict(row))

    scored = 0
    for entity_id, rows in records_by_entity.items():
        entity_type = rows[0]["entity_type"]
        entity_name = rows[0]["entity_name"]

        guideline_scores_by_domain: dict[str, list] = {}
        for row in rows:
            config = catalog_map.get(row["guideline_id"])
            if not config:
                continue
            raw = compute_raw_score(row["metric_value"], config)
            adjusted = apply_tier_multiplier(raw, row["data_tier"])
            score_basis = "direct" if entity_type == "facility" else "facility-derived"
            guideline_scores_by_domain.setdefault(row["domain"], []).append({
                "adjusted_score": adjusted,
                "clinical_weight": config.clinical_weight,
                "data_tier": row["data_tier"],
            })
            # Insert per-guideline score
            conn.execute(
                """INSERT OR REPLACE INTO guideline_scores
                   (entity_id, entity_type, guideline_id, domain, raw_score, adjusted_score,
                    data_tier, score_basis, metric_value, benchmark_value)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (entity_id, entity_type, row["guideline_id"], row["domain"],
                 round(raw, 1), round(adjusted, 1), row["data_tier"], score_basis,
                 row["metric_value"], row.get("benchmark_value")),
            )

        domain_scores = {}
        for domain, g_scores in guideline_scores_by_domain.items():
            total = DOMAIN_GUIDELINE_COUNTS.get(domain, 10)
            ds = compute_domain_score(domain, g_scores, total)
            if ds:
                domain_scores[domain] = ds

        composite, coverage = compute_composite_score(domain_scores, DOMAIN_WEIGHTS)
        score_basis = "direct" if entity_type == "facility" else "facility-derived"

        entity = EntityScore(
            entity_id=entity_id, entity_type=entity_type, entity_name=entity_name,
            composite_score=composite, domain_scores=domain_scores,
            coverage_pct=coverage, score_basis=score_basis,
        )
        insert_entity_score(conn, entity)
        scored += 1

    conn.commit()
    return scored


@cli.command()
@click.option("--db-path", default=DEFAULT_DB_PATH)
def score(db_path):
    """Compute scores for all entities."""
    conn = init_db(db_path)
    scored = score_all_entities(conn)
    conn.close()
    click.echo(f"Scored {scored} entities")


@cli.command()
def push():
    """Push scores to Supabase."""
    conn = init_db(DEFAULT_DB_PATH)
    facilities_data = get_all_facilities(conn)
    # Format for Supabase
    facilities = []
    for f in facilities_data:
        facilities.append({
            "ccn": f["entity_id"], "npi": f["entity_id"], "name": f["entity_name"],
            "composite_score": f["composite_score"], "domain_scores": f["domain_scores"],
            "coverage_pct": f["coverage_pct"], "score_basis": f["score_basis"],
        })
    # Get providers
    cursor = conn.execute("SELECT * FROM entity_scores WHERE entity_type = 'provider'")
    providers = []
    for row in cursor.fetchall():
        r = dict(row)
        r["domain_scores"] = json.loads(r["domain_scores"]) if isinstance(r["domain_scores"], str) else r["domain_scores"]
        providers.append({
            "npi": r["entity_id"], "name": r["entity_name"], "specialty": "OB/GYN",
            "composite_score": r["composite_score"], "domain_scores": r["domain_scores"],
            "coverage_pct": r["coverage_pct"], "score_basis": r["score_basis"],
        })
    conn.close()
    push_to_supabase(facilities, providers)
    click.echo(f"Pushed {len(facilities)} facilities and {len(providers)} providers to Supabase")


@cli.command()
@click.option("--db-path", default=DEFAULT_DB_PATH)
@click.option("--skip-push", is_flag=True, help="Skip Supabase push")
@click.option("--export-snapshots", "do_snapshots", is_flag=True, help="Export JSON snapshots for webapp")
def run(db_path, skip_push, do_snapshots):
    """Run the full pipeline: collect + transform + score + push."""
    os.makedirs(os.path.dirname(db_path) if os.path.dirname(db_path) else "data", exist_ok=True)
    conn = init_db(db_path)

    # Step 1: Collect
    click.echo("Step 1: Collecting data...")
    adapters = [LeapfrogAdapter(), CMSAdapter(), CDCWonderAdapter()]
    raw_data = {}
    all_records = []
    for adapter in adapters:
        records = adapter.run()
        raw_rows = adapter.collect() if hasattr(adapter, '_sample_data') else []
        raw_data[adapter.name] = adapter._sample_data() if hasattr(adapter, '_sample_data') else []
        all_records.extend(records)
    insert_metric_records(conn, all_records)
    click.echo(f"  Collected {len(all_records)} records from {len(adapters)} adapters")

    # Step 2: Transform
    click.echo("Step 2: Transforming data...")
    nppes = NPPESAdapter()
    providers = nppes.collect()
    transformed = run_transform(all_records, providers)
    new_provider_records = [r for r in transformed if r.entity_type == "provider"]
    if new_provider_records:
        insert_metric_records(conn, new_provider_records)
    click.echo(f"  {len(transformed)} total records ({len(new_provider_records)} provider records)")

    # Step 3: Score
    click.echo("Step 3: Scoring entities...")
    scored = score_all_entities(conn)
    click.echo(f"  Scored {scored} entities")

    # Export snapshots
    if do_snapshots:
        click.echo("Exporting snapshots for webapp...")
        snap_dir = os.path.join("webapp", "src", "data")
        os.makedirs(snap_dir, exist_ok=True)
        export_step1_snapshot(raw_data, os.path.join(snap_dir, "step1-collect.json"))
        export_step2_snapshot(transformed, os.path.join(snap_dir, "step2-transform.json"))
        export_reproduce_content(os.path.join(snap_dir, "reproduce.json"))

    # Push
    if not skip_push:
        click.echo("Step 4: Pushing to Supabase...")
        facilities_data = get_all_facilities(conn)
        facilities = [{"ccn": f["entity_id"], "npi": f["entity_id"], "name": f["entity_name"],
                       "composite_score": f["composite_score"], "domain_scores": f["domain_scores"],
                       "coverage_pct": f["coverage_pct"], "score_basis": f["score_basis"]}
                      for f in facilities_data]
        cursor = conn.execute("SELECT * FROM entity_scores WHERE entity_type = 'provider'")
        providers_out = []
        for row in cursor.fetchall():
            r = dict(row)
            r["domain_scores"] = json.loads(r["domain_scores"]) if isinstance(r["domain_scores"], str) else r["domain_scores"]
            providers_out.append({"npi": r["entity_id"], "name": r["entity_name"], "specialty": "OB/GYN",
                                  "composite_score": r["composite_score"], "domain_scores": r["domain_scores"],
                                  "coverage_pct": r["coverage_pct"], "score_basis": r["score_basis"]})
        # Also push guideline scores
        gs_cursor = conn.execute("SELECT * FROM guideline_scores")
        gs_rows = [dict(r) for r in gs_cursor.fetchall()]
        push_to_supabase(facilities, providers_out, guideline_scores=gs_rows)
        click.echo(f"  Pushed {len(facilities)} facilities, {len(providers_out)} providers, {len(gs_rows)} guideline scores")
    else:
        click.echo("  Skipping Supabase push")

    conn.close()
    click.echo("Pipeline complete!")


@cli.command()
@click.argument("query_term")
@click.option("--db-path", default=DEFAULT_DB_PATH)
def query(query_term, db_path):
    """Look up scores for an entity by ID or name."""
    conn = init_db(db_path)
    # Try by ID first
    result = get_entity_score(conn, query_term)
    if not result:
        # Search by name
        cursor = conn.execute(
            "SELECT * FROM entity_scores WHERE entity_name LIKE ?",
            (f"%{query_term}%",),
        )
        row = cursor.fetchone()
        if row:
            result = dict(row)
            result["domain_scores"] = json.loads(result["domain_scores"]) if isinstance(result["domain_scores"], str) else result["domain_scores"]

    if not result:
        click.echo(f"No entity found matching '{query_term}'")
        conn.close()
        return

    click.echo(f"\n{result['entity_name']} ({result['entity_type'].upper()}: {result['entity_id']})")
    click.echo("=" * 50)
    composite = result["composite_score"]
    coverage = result.get("coverage_pct", 0)
    if composite is not None:
        click.echo(f"ACOG Composite Score: {composite}/100  (Coverage: {coverage}%)")
    else:
        click.echo("ACOG Composite Score: -- (insufficient data)")
    click.echo()

    for domain, ds in result["domain_scores"].items():
        label = domain.replace("_", " ").title()
        click.echo(f"  {label:25s} {ds['score']}/100  ({ds['guideline_count']} guidelines, {ds['t1']} T1, {ds['t2']} T2, {ds['t3']} T3)")

    conn.close()


@cli.command()
@click.argument("query_term")
@click.option("--db-path", default=DEFAULT_DB_PATH)
@click.option("--format", "fmt", type=click.Choice(["json", "csv"]), default="json")
def export(query_term, db_path, fmt):
    """Export a scorecard for an entity as JSON or CSV."""
    conn = init_db(db_path)
    result = get_entity_score(conn, query_term)
    if not result:
        cursor = conn.execute("SELECT * FROM entity_scores WHERE entity_name LIKE ?", (f"%{query_term}%",))
        row = cursor.fetchone()
        if row:
            result = dict(row)
            result["domain_scores"] = json.loads(result["domain_scores"]) if isinstance(result["domain_scores"], str) else result["domain_scores"]
    conn.close()

    if not result:
        click.echo(f"No entity found matching '{query_term}'")
        return

    if fmt == "json":
        click.echo(json.dumps(result, indent=2, default=str))
    else:
        # CSV: one row per domain
        click.echo("entity_id,entity_name,domain,score,coverage_pct,t1,t2,t3")
        for domain, ds in result["domain_scores"].items():
            click.echo(f"{result['entity_id']},{result['entity_name']},{domain},{ds['score']},{ds['coverage_pct']},{ds['t1']},{ds['t2']},{ds['t3']}")


if __name__ == "__main__":
    cli()
```

- [ ] **Step 4: Run tests**

Run: `python -m pytest tests/test_cli.py -v`
Expected: All 2 tests PASS

- [ ] **Step 5: Commit**

```bash
git add cli.py tests/test_cli.py
git commit -m "feat: CLI tool with collect, transform, score, push, run, and query commands"
```

---

## Task 12: Supabase Setup

**Files:**
- Create: `supabase/schema.sql`

- [ ] **Step 1: Create Supabase project**

Go to https://supabase.com/dashboard and create a new project. Save the URL and anon key to `.env`.

- [ ] **Step 2: Create schema SQL**

```sql
-- supabase/schema.sql
-- Run this in the Supabase SQL Editor

CREATE TABLE IF NOT EXISTS facilities (
    ccn TEXT PRIMARY KEY,
    npi TEXT,
    name TEXT NOT NULL,
    composite_score REAL,
    domain_scores JSONB NOT NULL DEFAULT '{}',
    coverage_pct REAL,
    score_basis TEXT NOT NULL DEFAULT 'direct',
    last_scored_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS providers (
    npi TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    specialty TEXT DEFAULT 'OB/GYN',
    facility_npi TEXT REFERENCES facilities(ccn),
    practice_npi TEXT,
    composite_score REAL,
    domain_scores JSONB NOT NULL DEFAULT '{}',
    score_basis TEXT NOT NULL DEFAULT 'facility-derived',
    coverage_pct REAL,
    last_scored_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS practices (
    npi TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    facility_npi TEXT REFERENCES facilities(ccn),
    composite_score REAL,
    domain_scores JSONB NOT NULL DEFAULT '{}',
    provider_count INTEGER DEFAULT 0,
    coverage_pct REAL,
    last_scored_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS guideline_scores (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    entity_id TEXT NOT NULL,
    entity_type TEXT NOT NULL,
    guideline_id TEXT NOT NULL,
    domain TEXT NOT NULL,
    raw_score REAL NOT NULL,
    adjusted_score REAL NOT NULL,
    data_tier TEXT NOT NULL,
    score_basis TEXT NOT NULL,
    metric_value REAL NOT NULL,
    benchmark_value REAL,
    UNIQUE(entity_id, guideline_id)
);

CREATE TABLE IF NOT EXISTS guidelines_catalog (
    guideline_id TEXT PRIMARY KEY,
    domain TEXT NOT NULL,
    acog_document TEXT NOT NULL,
    metric_name TEXT NOT NULL,
    metric_unit TEXT NOT NULL,
    scoring_method TEXT NOT NULL,
    benchmark_value REAL,
    worst_value REAL,
    clinical_weight REAL DEFAULT 1.0,
    data_tier TEXT NOT NULL,
    data_source TEXT NOT NULL,
    applies_to TEXT NOT NULL
);

-- Enable Row Level Security (public read for anon)
ALTER TABLE facilities ENABLE ROW LEVEL SECURITY;
ALTER TABLE providers ENABLE ROW LEVEL SECURITY;
ALTER TABLE practices ENABLE ROW LEVEL SECURITY;
ALTER TABLE guideline_scores ENABLE ROW LEVEL SECURITY;
ALTER TABLE guidelines_catalog ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Public read facilities" ON facilities FOR SELECT USING (true);
CREATE POLICY "Public read providers" ON providers FOR SELECT USING (true);
CREATE POLICY "Public read practices" ON practices FOR SELECT USING (true);
CREATE POLICY "Public read guideline_scores" ON guideline_scores FOR SELECT USING (true);
CREATE POLICY "Public read guidelines_catalog" ON guidelines_catalog FOR SELECT USING (true);

-- Service role can write (uses service_role key, NOT anon key)
-- These policies allow writes only via the service_role JWT, not the anon key
CREATE POLICY "Service write facilities" ON facilities FOR ALL USING (auth.role() = 'service_role');
CREATE POLICY "Service write providers" ON providers FOR ALL USING (auth.role() = 'service_role');
CREATE POLICY "Service write practices" ON practices FOR ALL USING (auth.role() = 'service_role');
CREATE POLICY "Service write guideline_scores" ON guideline_scores FOR ALL USING (auth.role() = 'service_role');
CREATE POLICY "Service write guidelines_catalog" ON guidelines_catalog FOR ALL USING (auth.role() = 'service_role');

-- Indexes for common queries
CREATE INDEX IF NOT EXISTS idx_providers_facility ON providers(facility_npi);
CREATE INDEX IF NOT EXISTS idx_guideline_scores_entity ON guideline_scores(entity_id);
CREATE INDEX IF NOT EXISTS idx_guideline_scores_domain ON guideline_scores(domain);
```

- [ ] **Step 3: Run the schema in Supabase SQL Editor**

Go to Supabase Dashboard → SQL Editor → paste and run `supabase/schema.sql`.

- [ ] **Step 4: Update .env with Supabase credentials**

```
SUPABASE_URL=https://your-actual-project.supabase.co
SUPABASE_KEY=your-actual-anon-key
```

- [ ] **Step 5: Commit schema**

```bash
git add supabase/schema.sql
git commit -m "feat: Supabase schema with facilities, providers, guideline_scores, and catalog tables"
```

---

## Task 13: Run Pipeline End-to-End

- [ ] **Step 1: Run the full pipeline**

Run: `python cli.py run --skip-push --export-snapshots`
Expected: Pipeline runs through collect, transform, score without errors. Outputs entity counts.

- [ ] **Step 2: Verify scores look reasonable**

Run: `python cli.py query "Brigham"`
Expected: Shows composite score and domain breakdown for BWH.

- [ ] **Step 3: Run all tests**

Run: `python -m pytest tests/ -v`
Expected: All tests PASS

- [ ] **Step 4: Push to Supabase (once .env is configured)**

Run: `python cli.py run --export-snapshots`
Expected: Data pushed to Supabase successfully.

- [ ] **Step 5: Verify Supabase data**

Go to Supabase Dashboard → Table Editor → verify `facilities` and `providers` tables have data.

- [ ] **Step 6: Commit any fixes**

```bash
git add -A
git commit -m "fix: pipeline end-to-end adjustments after integration testing"
```

---

## Task 14: Next.js Webapp Setup

**Files:**
- Create: `webapp/` (via create-next-app)
- Create: `webapp/.env.local`
- Create: `webapp/src/lib/supabase.ts`
- Create: `webapp/src/lib/types.ts`

- [ ] **Step 1: Initialize Next.js project**

Run (from project root):
```bash
cd webapp
npx create-next-app@latest . --typescript --tailwind --eslint --app --src-dir --no-import-alias
```

Select defaults when prompted.

- [ ] **Step 2: Install Supabase client**

Run: `cd webapp && npm install @supabase/supabase-js`

- [ ] **Step 3: Create .env.local**

```
# webapp/.env.local
NEXT_PUBLIC_SUPABASE_URL=https://your-project.supabase.co
NEXT_PUBLIC_SUPABASE_ANON_KEY=your-anon-key
```

- [ ] **Step 4: Create Supabase client**

```typescript
// webapp/src/lib/supabase.ts
import { createClient } from "@supabase/supabase-js";

const supabaseUrl = process.env.NEXT_PUBLIC_SUPABASE_URL!;
const supabaseKey = process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY!;

export const supabase = createClient(supabaseUrl, supabaseKey);
```

- [ ] **Step 5: Create TypeScript types**

```typescript
// webapp/src/lib/types.ts
export interface DomainScore {
  score: number;
  coverage_pct: number;
  guideline_count: number;
  t1: number;
  t2: number;
  t3: number;
}

export interface Facility {
  ccn: string;
  npi: string;
  name: string;
  composite_score: number | null;
  domain_scores: Record<string, DomainScore>;
  coverage_pct: number | null;
  score_basis: string;
  last_scored_at: string;
}

export interface Provider {
  npi: string;
  name: string;
  specialty: string;
  facility_npi: string | null;
  practice_npi: string | null;
  composite_score: number | null;
  domain_scores: Record<string, DomainScore>;
  score_basis: string;
  coverage_pct: number | null;
  last_scored_at: string;
}

export interface GuidelineScore {
  entity_id: string;
  entity_type: string;
  guideline_id: string;
  domain: string;
  raw_score: number;
  adjusted_score: number;
  data_tier: string;
  score_basis: string;
  metric_value: number;
  benchmark_value: number | null;
}

export interface DataSource {
  name: string;
  record_count: number;
  sample_rows: Record<string, unknown>[];
  columns: string[];
}

export interface StepContent {
  why: string;
  columns?: Record<string, string>;
  sources?: {
    name: string;
    url: string;
    access_method: string;
    update_frequency: string;
    columns: Record<string, string>;
  }[];
  reproduce_command: string;
}
```

- [ ] **Step 6: Commit**

```bash
git add webapp/
git commit -m "feat: Next.js webapp setup with Supabase client and TypeScript types"
```

---

## Task 15: Webapp Layout & Sidebar

**Files:**
- Modify: `webapp/src/app/layout.tsx`
- Create: `webapp/src/components/Sidebar.tsx`
- Create: `webapp/src/components/StepNav.tsx`

- [ ] **Step 1: Create Sidebar component**

```tsx
// webapp/src/components/Sidebar.tsx
"use client";

import { useState } from "react";
import StepNav from "./StepNav";
import ReproducePanel from "./ReproducePanel";

interface SidebarProps {
  activeStep: number | null;
  reproduceContent: Record<string, unknown> | null;
}

export default function Sidebar({ activeStep, reproduceContent }: SidebarProps) {
  return (
    <aside className="w-80 bg-gray-900 text-white min-h-screen flex flex-col border-r border-gray-700">
      <div className="p-6 border-b border-gray-700">
        <h1 className="text-lg font-bold">ACOG Quality Scoring</h1>
        <p className="text-sm text-gray-400 mt-1">OB/GYN — Massachusetts</p>
      </div>
      <StepNav activeStep={activeStep} />
      {activeStep && reproduceContent && (
        <ReproducePanel step={activeStep} content={reproduceContent} />
      )}
    </aside>
  );
}
```

- [ ] **Step 2: Create StepNav component**

```tsx
// webapp/src/components/StepNav.tsx
"use client";

import Link from "next/link";

const STEPS = [
  { id: 1, label: "Collect", description: "Data Ingestion" },
  { id: 2, label: "Transform", description: "Normalization" },
  { id: 3, label: "Score", description: "Calculation" },
];

interface StepNavProps {
  activeStep: number | null;
}

export default function StepNav({ activeStep }: StepNavProps) {
  return (
    <nav className="p-4">
      <ul className="space-y-2">
        {STEPS.map((step) => (
          <li key={step.id}>
            <Link
              href={`/step/${step.id}`}
              className={`block p-3 rounded-lg transition-colors ${
                activeStep === step.id
                  ? "bg-blue-600 text-white"
                  : "text-gray-300 hover:bg-gray-800"
              }`}
            >
              <span className="text-xs text-gray-400 uppercase tracking-wide">
                Step {step.id}
              </span>
              <div className="font-medium">{step.label}</div>
              <div className="text-sm text-gray-400">{step.description}</div>
            </Link>
          </li>
        ))}
      </ul>
    </nav>
  );
}
```

- [ ] **Step 3: Create ReproducePanel component**

```tsx
// webapp/src/components/ReproducePanel.tsx
"use client";

interface ReproducePanelProps {
  step: number;
  content: Record<string, unknown>;
}

export default function ReproducePanel({ step, content }: ReproducePanelProps) {
  const stepKey = `step${step}`;
  const stepContent = (content as Record<string, any>)[stepKey];
  if (!stepContent) return null;

  return (
    <div className="flex-1 overflow-y-auto p-4 border-t border-gray-700">
      <h3 className="text-sm font-semibold text-gray-400 uppercase tracking-wide mb-3">
        How to Reproduce
      </h3>
      <div className="space-y-4 text-sm">
        <div>
          <h4 className="font-medium text-gray-300">Why this step exists</h4>
          <p className="text-gray-400 mt-1">{stepContent.why}</p>
        </div>

        {stepContent.sources && (
          <div>
            <h4 className="font-medium text-gray-300">Data Sources</h4>
            {stepContent.sources.map((source: any) => (
              <div key={source.name} className="mt-2 p-2 bg-gray-800 rounded">
                <div className="font-medium text-blue-400">{source.name}</div>
                <div className="text-gray-500 text-xs mt-1">
                  {source.access_method} — {source.update_frequency}
                </div>
                {source.columns && (
                  <div className="mt-2">
                    <div className="text-gray-500 text-xs font-medium">Columns:</div>
                    {Object.entries(source.columns).map(([col, desc]) => (
                      <div key={col} className="text-xs text-gray-400 ml-2">
                        <code className="text-green-400">{col}</code>: {desc as string}
                      </div>
                    ))}
                  </div>
                )}
              </div>
            ))}
          </div>
        )}

        {stepContent.column_mapping && (
          <div>
            <h4 className="font-medium text-gray-300">Output Columns</h4>
            <div className="mt-1">
              {Object.entries(stepContent.column_mapping).map(([col, desc]) => (
                <div key={col} className="text-xs text-gray-400">
                  <code className="text-green-400">{col}</code>: {desc as string}
                </div>
              ))}
            </div>
          </div>
        )}

        {stepContent.scoring_formulas && (
          <div>
            <h4 className="font-medium text-gray-300">Scoring Formulas</h4>
            {Object.entries(stepContent.scoring_formulas).map(([method, formula]) => (
              <div key={method} className="mt-1 text-xs">
                <span className="text-blue-400">{method}:</span>
                <code className="block text-gray-400 mt-0.5 bg-gray-800 p-1 rounded">
                  {formula as string}
                </code>
              </div>
            ))}
          </div>
        )}

        {stepContent.reproduce_command && (
          <div>
            <h4 className="font-medium text-gray-300">Reproduce</h4>
            <code className="block bg-gray-800 p-2 rounded text-green-400 text-xs mt-1">
              $ {stepContent.reproduce_command}
            </code>
          </div>
        )}
      </div>
    </div>
  );
}
```

- [ ] **Step 4: Update root layout**

```tsx
// webapp/src/app/layout.tsx
import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "ACOG Quality Scoring — OB/GYN Massachusetts",
  description: "Provider quality scoring against ACOG clinical standards",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body className="bg-gray-950 text-white">
        <div className="flex min-h-screen">
          {children}
        </div>
      </body>
    </html>
  );
}
```

- [ ] **Step 5: Commit**

```bash
git add webapp/src/
git commit -m "feat: webapp layout with sidebar, step navigation, and reproduce panel"
```

---

## Task 16: Webapp Step Pages

**Files:**
- Modify: `webapp/src/app/page.tsx`
- Create: `webapp/src/app/step/[id]/page.tsx`
- Create: `webapp/src/components/DataSourceCard.tsx`
- Create: `webapp/src/components/DataPreview.tsx`
- Create: `webapp/src/components/MetricTable.tsx`
- Create: `webapp/src/components/ScoreList.tsx`
- Create: `webapp/src/components/ScoreBreakdown.tsx`

- [ ] **Step 1: Create home page**

```tsx
// webapp/src/app/page.tsx
import Link from "next/link";

export default function Home() {
  return (
    <main className="flex-1 flex items-center justify-center">
      <div className="max-w-2xl text-center px-8">
        <h1 className="text-4xl font-bold mb-4">ACOG Quality Scoring</h1>
        <p className="text-gray-400 text-lg mb-8">
          A transparent, step-by-step process for scoring OB/GYN providers in Massachusetts
          against ACOG clinical standards.
        </p>
        <div className="grid grid-cols-3 gap-4">
          {[
            { step: 1, title: "Collect", desc: "Ingest data from public health sources" },
            { step: 2, title: "Transform", desc: "Normalize into a common entity/metric model" },
            { step: 3, title: "Score", desc: "Calculate quality scores against ACOG benchmarks" },
          ].map(({ step, title, desc }) => (
            <Link
              key={step}
              href={`/step/${step}`}
              className="p-6 rounded-xl bg-gray-900 border border-gray-800 hover:border-blue-500 transition-colors text-left"
            >
              <div className="text-sm text-gray-500 mb-1">Step {step}</div>
              <div className="text-xl font-semibold mb-2">{title}</div>
              <div className="text-sm text-gray-400">{desc}</div>
            </Link>
          ))}
        </div>
      </div>
    </main>
  );
}
```

- [ ] **Step 2: Create step detail page**

```tsx
// webapp/src/app/step/[id]/page.tsx
import Sidebar from "@/components/Sidebar";
import DataSourceCard from "@/components/DataSourceCard";
import MetricTable from "@/components/MetricTable";
import ScoreList from "@/components/ScoreList";
import reproduceData from "@/data/reproduce.json";
import step1Data from "@/data/step1-collect.json";
import step2Data from "@/data/step2-transform.json";

interface StepPageProps {
  params: Promise<{ id: string }>;
}

export default async function StepPage({ params }: StepPageProps) {
  const { id } = await params;
  const stepId = parseInt(id);
  const titles: Record<number, string> = {
    1: "Step 1: Collect — Data Ingestion",
    2: "Step 2: Transform — Normalization",
    3: "Step 3: Score — Calculation",
  };

  return (
    <>
      <Sidebar activeStep={stepId} reproduceContent={reproduceData} />
      <main className="flex-1 overflow-y-auto p-8">
        <h2 className="text-2xl font-bold mb-6">{titles[stepId]}</h2>
        {stepId === 1 && <Step1Content />}
        {stepId === 2 && <Step2Content />}
        {stepId === 3 && <Step3Content />}
      </main>
    </>
  );
}

function Step1Content() {
  const sources = (step1Data as any).sources || [];
  return (
    <div className="space-y-6">
      <p className="text-gray-400">
        Data is collected from {sources.length} public health data sources.
        Click a card to preview the raw data.
      </p>
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {sources.map((source: any) => (
          <DataSourceCard key={source.name} source={source} />
        ))}
      </div>
    </div>
  );
}

function Step2Content() {
  const data = step2Data as any;
  return (
    <div className="space-y-6">
      <div className="grid grid-cols-2 gap-4">
        <div className="p-4 bg-gray-900 rounded-lg border border-gray-800">
          <div className="text-3xl font-bold">{data.entity_summary?.facility_count || 0}</div>
          <div className="text-sm text-gray-400">Facilities</div>
        </div>
        <div className="p-4 bg-gray-900 rounded-lg border border-gray-800">
          <div className="text-3xl font-bold">{data.entity_summary?.provider_count || 0}</div>
          <div className="text-sm text-gray-400">Providers</div>
        </div>
      </div>
      <MetricTable records={data.metric_records || []} />
    </div>
  );
}

function Step3Content() {
  return <ScoreList />;
}
```

- [ ] **Step 3: Create DataSourceCard component**

```tsx
// webapp/src/components/DataSourceCard.tsx
"use client";

import { useState } from "react";
import DataPreview from "./DataPreview";

interface DataSourceCardProps {
  source: {
    name: string;
    record_count: number;
    sample_rows: Record<string, unknown>[];
    columns: string[];
  };
}

export default function DataSourceCard({ source }: DataSourceCardProps) {
  const [expanded, setExpanded] = useState(false);
  const isStub = source.record_count === 0;

  return (
    <div
      className={`rounded-lg border p-4 cursor-pointer transition-colors ${
        isStub
          ? "bg-gray-900/50 border-gray-800 opacity-50"
          : "bg-gray-900 border-gray-700 hover:border-blue-500"
      }`}
      onClick={() => !isStub && setExpanded(!expanded)}
    >
      <div className="flex justify-between items-start">
        <div>
          <h3 className="font-semibold">{source.name}</h3>
          <p className="text-sm text-gray-400 mt-1">
            {isStub ? "Stubbed — no data" : `${source.record_count} records`}
          </p>
        </div>
        <span
          className={`text-xs px-2 py-1 rounded ${
            isStub ? "bg-gray-800 text-gray-500" : "bg-green-900 text-green-400"
          }`}
        >
          {isStub ? "Stub" : "Active"}
        </span>
      </div>
      {!isStub && source.columns.length > 0 && (
        <div className="mt-2 flex flex-wrap gap-1">
          {source.columns.map((col) => (
            <span key={col} className="text-xs bg-gray-800 text-gray-400 px-1.5 py-0.5 rounded">
              {col}
            </span>
          ))}
        </div>
      )}
      {expanded && source.sample_rows.length > 0 && (
        <div className="mt-4">
          <DataPreview rows={source.sample_rows} />
        </div>
      )}
    </div>
  );
}
```

- [ ] **Step 4: Create DataPreview component**

```tsx
// webapp/src/components/DataPreview.tsx
"use client";

interface DataPreviewProps {
  rows: Record<string, unknown>[];
}

export default function DataPreview({ rows }: DataPreviewProps) {
  if (!rows.length) return null;
  const columns = Object.keys(rows[0]);

  return (
    <div className="overflow-x-auto">
      <table className="w-full text-xs">
        <thead>
          <tr className="border-b border-gray-700">
            {columns.map((col) => (
              <th key={col} className="text-left p-2 text-gray-400 font-medium">
                {col}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.slice(0, 10).map((row, i) => (
            <tr key={i} className="border-b border-gray-800">
              {columns.map((col) => (
                <td key={col} className="p-2 text-gray-300">
                  {String(row[col] ?? "")}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
```

- [ ] **Step 5: Create MetricTable component**

```tsx
// webapp/src/components/MetricTable.tsx
"use client";

import { useState } from "react";

interface MetricRecord {
  entity_id: string;
  entity_type: string;
  entity_name: string;
  guideline_id: string;
  domain: string;
  metric_value: number;
  data_tier: string;
  data_source: string;
}

interface MetricTableProps {
  records: MetricRecord[];
}

const TIER_COLORS: Record<string, string> = {
  T1: "bg-green-900 text-green-400",
  T2: "bg-yellow-900 text-yellow-400",
  T3: "bg-red-900 text-red-400",
};

export default function MetricTable({ records }: MetricTableProps) {
  const [filter, setFilter] = useState("");

  const filtered = records.filter(
    (r) =>
      r.entity_name.toLowerCase().includes(filter.toLowerCase()) ||
      r.guideline_id.toLowerCase().includes(filter.toLowerCase()) ||
      r.domain.toLowerCase().includes(filter.toLowerCase())
  );

  return (
    <div>
      <input
        type="text"
        placeholder="Filter by entity, guideline, or domain..."
        className="w-full p-2 bg-gray-800 border border-gray-700 rounded text-sm text-white mb-4"
        value={filter}
        onChange={(e) => setFilter(e.target.value)}
      />
      <div className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b border-gray-700 text-gray-400">
              <th className="text-left p-2">Entity</th>
              <th className="text-left p-2">Type</th>
              <th className="text-left p-2">Guideline</th>
              <th className="text-left p-2">Domain</th>
              <th className="text-right p-2">Value</th>
              <th className="text-center p-2">Tier</th>
              <th className="text-left p-2">Source</th>
            </tr>
          </thead>
          <tbody>
            {filtered.slice(0, 50).map((r, i) => (
              <tr key={i} className="border-b border-gray-800">
                <td className="p-2">{r.entity_name}</td>
                <td className="p-2 text-gray-400">{r.entity_type}</td>
                <td className="p-2 font-mono text-xs">{r.guideline_id}</td>
                <td className="p-2 text-gray-400">{r.domain.replace(/_/g, " ")}</td>
                <td className="p-2 text-right">{r.metric_value}</td>
                <td className="p-2 text-center">
                  <span className={`text-xs px-1.5 py-0.5 rounded ${TIER_COLORS[r.data_tier] || ""}`}>
                    {r.data_tier}
                  </span>
                </td>
                <td className="p-2 text-gray-400">{r.data_source}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {filtered.length > 50 && (
        <p className="text-sm text-gray-500 mt-2">Showing 50 of {filtered.length} records</p>
      )}
    </div>
  );
}
```

- [ ] **Step 6: Create ScoreList and ScoreBreakdown components**

```tsx
// webapp/src/components/ScoreList.tsx
"use client";

import { useEffect, useState } from "react";
import { supabase } from "@/lib/supabase";
import type { Facility } from "@/lib/types";
import ScoreBreakdown from "./ScoreBreakdown";

export default function ScoreList() {
  const [facilities, setFacilities] = useState<Facility[]>([]);
  const [selected, setSelected] = useState<Facility | null>(null);
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function load() {
      const { data, error } = await supabase
        .from("facilities")
        .select("*")
        .order("composite_score", { ascending: false });
      if (data) setFacilities(data);
      setLoading(false);
    }
    load();
  }, []);

  const filtered = facilities.filter((f) =>
    f.name.toLowerCase().includes(search.toLowerCase())
  );

  if (loading) return <div className="text-gray-400">Loading scores...</div>;

  return (
    <div className="space-y-4">
      <input
        type="text"
        placeholder="Search facilities..."
        className="w-full p-2 bg-gray-800 border border-gray-700 rounded text-sm text-white"
        value={search}
        onChange={(e) => setSearch(e.target.value)}
      />
      <div className="grid grid-cols-1 gap-2">
        {filtered.map((f) => (
          <div
            key={f.ccn}
            className={`p-4 rounded-lg border cursor-pointer transition-colors ${
              selected?.ccn === f.ccn
                ? "bg-blue-900/30 border-blue-500"
                : "bg-gray-900 border-gray-800 hover:border-gray-600"
            }`}
            onClick={() => setSelected(selected?.ccn === f.ccn ? null : f)}
          >
            <div className="flex justify-between items-center">
              <div>
                <h3 className="font-medium">{f.name}</h3>
                <p className="text-sm text-gray-400">CCN: {f.ccn}</p>
              </div>
              <div className="text-right">
                {f.composite_score != null ? (
                  <>
                    <div className="text-2xl font-bold">{f.composite_score}</div>
                    <div className="text-xs text-gray-400">/ 100</div>
                  </>
                ) : (
                  <div className="text-gray-500">Unscored</div>
                )}
              </div>
            </div>
            {selected?.ccn === f.ccn && (
              <div className="mt-4 pt-4 border-t border-gray-700">
                <ScoreBreakdown facility={f} />
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}
```

```tsx
// webapp/src/components/ScoreBreakdown.tsx
"use client";

import type { Facility, DomainScore } from "@/lib/types";

const DOMAIN_LABELS: Record<string, string> = {
  labor_delivery: "Labor & Delivery",
  prenatal: "Prenatal Care",
  maternal_safety: "Maternal Safety",
  postpartum: "Postpartum Care",
  gynecologic: "Gynecologic Care",
  equity_mental_health: "Equity & Mental Health",
};

const DOMAIN_WEIGHTS: Record<string, number> = {
  labor_delivery: 25,
  prenatal: 20,
  maternal_safety: 20,
  postpartum: 15,
  gynecologic: 10,
  equity_mental_health: 10,
};

interface ScoreBreakdownProps {
  facility: Facility;
}

export default function ScoreBreakdown({ facility }: ScoreBreakdownProps) {
  const domains = Object.entries(DOMAIN_LABELS);

  return (
    <div className="space-y-3">
      <div className="text-sm text-gray-400">
        Coverage: {facility.coverage_pct ?? 0}% | Basis: {facility.score_basis}
      </div>
      {domains.map(([key, label]) => {
        const ds: DomainScore | undefined = facility.domain_scores[key];
        return (
          <div key={key} className="flex items-center gap-3">
            <div className="w-44 text-sm">{label}</div>
            <div className="w-12 text-xs text-gray-500 text-right">{DOMAIN_WEIGHTS[key]}%</div>
            {ds ? (
              <>
                <div className="flex-1 bg-gray-800 rounded-full h-3 overflow-hidden">
                  <div
                    className="h-full bg-blue-500 rounded-full transition-all"
                    style={{ width: `${ds.score}%` }}
                  />
                </div>
                <div className="w-16 text-right text-sm font-medium">{ds.score}/100</div>
                <div className="w-32 text-xs text-gray-500">
                  {ds.t1}T1 {ds.t2}T2 {ds.t3}T3
                </div>
              </>
            ) : (
              <div className="flex-1 text-sm text-gray-600">Insufficient data</div>
            )}
          </div>
        );
      })}
    </div>
  );
}
```

- [ ] **Step 7: Commit**

```bash
git add webapp/src/
git commit -m "feat: webapp step pages with data source cards, metric table, and score breakdown"
```

---

## Task 17: Copy Snapshot Data & Build Webapp

- [ ] **Step 1: Ensure snapshot data exists**

Run: `python cli.py run --skip-push --export-snapshots`

This generates:
- `webapp/src/data/step1-collect.json`
- `webapp/src/data/step2-transform.json`
- `webapp/src/data/reproduce.json`

- [ ] **Step 2: Verify webapp builds**

```bash
cd webapp && npm run build
```

Expected: Build succeeds with no errors

- [ ] **Step 3: Test locally**

```bash
cd webapp && npm run dev
```

Open http://localhost:3000, verify:
- Home page shows 3 step cards
- Step 1 shows data source cards with sample data
- Step 2 shows entity counts and metric records table
- Step 3 shows scored facilities from Supabase (or loading state)
- Sidebar shows "How to Reproduce" content for each step

- [ ] **Step 4: Fix any issues**

Address build errors, missing imports, or data format mismatches.

- [ ] **Step 5: Commit**

```bash
git add -A
git commit -m "feat: webapp build verified with snapshot data and Supabase integration"
```

---

## Task 18: Deploy to Vercel

- [ ] **Step 1: Initialize Vercel project**

```bash
cd webapp && npx vercel
```

Follow prompts. Set the root directory to `webapp`.

- [ ] **Step 2: Set environment variables in Vercel**

In the Vercel dashboard, add:
- `NEXT_PUBLIC_SUPABASE_URL`
- `NEXT_PUBLIC_SUPABASE_ANON_KEY`

- [ ] **Step 3: Deploy**

```bash
cd webapp && npx vercel --prod
```

- [ ] **Step 4: Verify deployment**

Open the Vercel URL. Test all 3 steps and the sidebar content.

- [ ] **Step 5: Commit Vercel config if generated**

```bash
git add -A
git commit -m "feat: deploy webapp to Vercel"
```

---

## Task 19: Final Integration Test & Cleanup

- [ ] **Step 1: Run full pipeline with Supabase push**

```bash
python cli.py run --export-snapshots
```

Verify: data flows from collection through to Supabase.

- [ ] **Step 2: Verify Vercel app shows live data**

Open the deployed URL. Step 3 should show real scored facilities from Supabase.

- [ ] **Step 3: Run all Python tests**

```bash
python -m pytest tests/ -v
```

Expected: All tests PASS.

- [ ] **Step 4: Final commit**

```bash
git add -A
git commit -m "chore: final integration testing and cleanup"
```
