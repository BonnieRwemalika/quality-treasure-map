# Five-Dimension Utilization Scoring Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Score 537 MA OB-GYN providers across 5 dimensions (ACOG concordance + 4 utilization dimensions) using CMS Medicare billing data fetched via API.

**Architecture:** Extend the existing ACOG pipeline with a `CMSPhysicianAdapter` that fetches/caches billing data, 4 scoring modules (peer comparison, volume adequacy, payer diversity, billing quality), a shared utilities module, and an orchestrator. New `utilization_scores` DB table stores results. CLI `run` command gains a Step 5. Each scorer is a pure function: data in, scores out.

**Tech Stack:** Python 3.11+, SQLite, requests, pytest. CMS data.cms.gov REST API. No new dependencies beyond `requests` (already in requirements.txt).

**Spec:** `docs/superpowers/specs/2026-03-31-five-dimension-utilization-scoring-design.md`

---

## File Structure

### New files (8):

| File | Responsibility |
|---|---|
| `pipeline/adapters/cms_physician.py` | Fetch CMS billing data via API, cache to JSON, group by NPI |
| `pipeline/utilization_common.py` | Shared utilities: peer cohort builder, HCPCS category mapper, percentile calculator, subspecialist detector |
| `pipeline/peer_comparison.py` | Dimension 2: reference code set, 3-metric scoring (code coverage, category coverage, volume concordance) |
| `pipeline/volume_adequacy.py` | Dimension 3: 10-category trace billing detection with peer-derived floors |
| `pipeline/payer_diversity.py` | Dimension 4: Medicare/NPPES cross-reference payer overlap scoring |
| `pipeline/billing_quality.py` | Dimension 5: charge ratios, green/red flags, consistency checks |
| `pipeline/utilization_scoring.py` | Orchestrator: calls all 4 scorers, computes composites, writes DB |
| `tests/test_utilization_scoring.py` | All unit tests for the 7 modules above |

### Modified files (2):

| File | Changes |
|---|---|
| `pipeline/db.py` | Add `utilization_scores` table creation in `init_db()`, add `insert_utilization_score()` and `get_utilization_score()` |
| `cli.py` | Add Step 5 to `run` command, add `--skip-utilization` and `--refresh-cms` flags, update `query` to show 5 dimensions |

---

## Task 1: Database Schema — `utilization_scores` Table

**Files:**
- Modify: `pipeline/db.py`
- Test: `tests/test_utilization_scoring.py`

- [ ] **Step 1: Write failing test for DB table creation and insert/query**

Create `tests/test_utilization_scoring.py`:

```python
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
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_utilization_scoring.py -v`
Expected: FAIL — `ImportError: cannot import name 'insert_utilization_score' from 'pipeline.db'`

- [ ] **Step 3: Add utilization_scores table and functions to db.py**

Add to `pipeline/db.py` — inside `init_db()`, add this table creation after the existing `CREATE TABLE` statements:

```python
        CREATE TABLE IF NOT EXISTS utilization_scores (
            npi TEXT PRIMARY KEY,
            provider_name TEXT NOT NULL,
            taxonomy_code TEXT,
            is_subspecialist BOOLEAN DEFAULT 0,
            state TEXT NOT NULL,
            peer_comparison_score REAL,
            volume_adequacy_score REAL,
            payer_diversity_score REAL,
            billing_quality_score REAL,
            utilization_composite REAL,
            acog_composite REAL,
            overall_composite REAL,
            detail_json TEXT NOT NULL,
            scored_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
```

Add two new functions at the bottom of `pipeline/db.py`:

```python
def insert_utilization_score(conn, row: dict) -> None:
    conn.execute(
        """INSERT OR REPLACE INTO utilization_scores
           (npi, provider_name, taxonomy_code, is_subspecialist, state,
            peer_comparison_score, volume_adequacy_score, payer_diversity_score,
            billing_quality_score, utilization_composite, acog_composite,
            overall_composite, detail_json)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            row["npi"], row["provider_name"], row.get("taxonomy_code"),
            row.get("is_subspecialist", False), row["state"],
            row.get("peer_comparison_score"), row.get("volume_adequacy_score"),
            row.get("payer_diversity_score"), row.get("billing_quality_score"),
            row.get("utilization_composite"), row.get("acog_composite"),
            row.get("overall_composite"), row["detail_json"],
        ),
    )
    conn.commit()


def get_utilization_score(conn, npi: str) -> dict | None:
    cursor = conn.execute("SELECT * FROM utilization_scores WHERE npi = ?", (npi,))
    row = cursor.fetchone()
    return dict(row) if row else None
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `pytest tests/test_utilization_scoring.py -v`
Expected: 2 passed

- [ ] **Step 5: Commit**

```bash
git add pipeline/db.py tests/test_utilization_scoring.py
git commit -m "feat: add utilization_scores table and insert/query functions"
```

---

## Task 2: Shared Utilities — `utilization_common.py`

**Files:**
- Create: `pipeline/utilization_common.py`
- Test: `tests/test_utilization_scoring.py`

- [ ] **Step 1: Write failing tests for shared utilities**

Append to `tests/test_utilization_scoring.py`:

```python
from pipeline.utilization_common import (
    build_peer_cohort,
    get_provider_total_services,
    classify_hcpcs,
    detect_subspecialist,
    compute_percentile,
)


def test_get_provider_total_services():
    rows = [
        {"Tot_Srvcs": "100", "HCPCS_Cd": "99213"},
        {"Tot_Srvcs": "50", "HCPCS_Cd": "99214"},
    ]
    assert get_provider_total_services(rows) == 150


def test_classify_hcpcs_office_visit():
    assert classify_hcpcs("99213") == "Office Visits"
    assert classify_hcpcs("99204") == "Office Visits"


def test_classify_hcpcs_obstetric():
    assert classify_hcpcs("59400") == "Obstetric Care"
    assert classify_hcpcs("59510") == "Obstetric Care"


def test_classify_hcpcs_ultrasound():
    assert classify_hcpcs("76830") == "Ultrasound"
    assert classify_hcpcs("76805") == "Ultrasound"


def test_classify_hcpcs_gyn_procedures():
    assert classify_hcpcs("58558") == "GYN Procedures"
    assert classify_hcpcs("57452") == "GYN Procedures"


def test_classify_hcpcs_screening():
    assert classify_hcpcs("G0101") == "Screening & POC"
    assert classify_hcpcs("Q0091") == "Screening & POC"


def test_classify_hcpcs_antepartum():
    assert classify_hcpcs("59025") == "Antepartum Surveillance"


def test_classify_hcpcs_unknown():
    assert classify_hcpcs("00000") == "Other"


def test_build_peer_cohort_filters_by_min_services():
    data = [
        {"Rndrng_NPI": "111", "Tot_Srvcs": "80", "Rndrng_Prvdr_Ent_Cd": "I"},
        {"Rndrng_NPI": "111", "Tot_Srvcs": "30", "Rndrng_Prvdr_Ent_Cd": "I"},
        {"Rndrng_NPI": "222", "Tot_Srvcs": "40", "Rndrng_Prvdr_Ent_Cd": "I"},
    ]
    cohort = build_peer_cohort(data, min_services=100)
    assert "111" in cohort  # 80+30=110 >= 100
    assert "222" not in cohort  # 40 < 100


def test_build_peer_cohort_excludes_organizations():
    data = [
        {"Rndrng_NPI": "111", "Tot_Srvcs": "200", "Rndrng_Prvdr_Ent_Cd": "O"},
    ]
    cohort = build_peer_cohort(data, min_services=100)
    assert "111" not in cohort


def test_detect_subspecialist():
    nppes = [
        {"npi": "111", "taxonomy_code": "207V00000X"},
        {"npi": "222", "taxonomy_code": "207VM0101X"},
    ]
    assert detect_subspecialist("111", nppes) == (False, "")
    assert detect_subspecialist("222", nppes) == (True, "Maternal-Fetal Medicine")
    assert detect_subspecialist("999", nppes) == (False, "")


def test_compute_percentile():
    dist = [10, 20, 30, 40, 50]
    assert compute_percentile(10, dist) == pytest.approx(0.0, abs=0.01)
    assert compute_percentile(50, dist) == pytest.approx(1.0, abs=0.01)
    assert compute_percentile(30, dist) == pytest.approx(0.5, abs=0.01)
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `pytest tests/test_utilization_scoring.py::test_get_provider_total_services -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'pipeline.utilization_common'`

- [ ] **Step 3: Implement utilization_common.py**

Create `pipeline/utilization_common.py`:

```python
"""Shared utilities for utilization scoring (Dimensions 2-5)."""

HCPCS_CATEGORIES = {
    "Office Visits": [
        "99202", "99203", "99204", "99205",
        "99211", "99212", "99213", "99214", "99215",
    ],
    "Obstetric Care": [
        "59400", "59410", "59425", "59426", "59430", "59510", "59610",
    ],
    "Antepartum Surveillance": ["59025", "76818"],
    "Ultrasound": [
        "76801", "76805", "76811", "76815", "76816", "76817",
        "76830", "76856", "76857",
    ],
    "GYN Procedures": [
        "57288", "57452", "57454", "57455", "57460",
        "58100", "58300", "58301", "58558", "58559", "58560", "58563",
        "58661", "58662", "58670", "58671",
        "11982", "11983",
    ],
    "Screening & POC": [
        "G0101", "Q0091", "88175", "88142",
        "81002", "81003", "81025", "36415",
    ],
}

# Reverse lookup: code -> category
_CODE_TO_CATEGORY = {}
for _cat, _codes in HCPCS_CATEGORIES.items():
    for _code in _codes:
        _CODE_TO_CATEGORY[_code] = _cat

SUBSPECIALTY_CODES = {
    "207VM0101X": "Maternal-Fetal Medicine",
    "207VG0400X": "Gynecologic Oncology",
    "207VE0102X": "Reproductive Endocrinology",
    "207VF0040X": "Female Pelvic Medicine",
    "207VB0002X": "Bariatric Medicine",
    "207VC0200X": "Critical Care",
    "207VH0002X": "Hospice/Palliative",
}


def get_provider_total_services(rows: list[dict]) -> int:
    """Sum Tot_Srvcs across all HCPCS codes for a provider."""
    return sum(int(float(r["Tot_Srvcs"])) for r in rows)


def classify_hcpcs(code: str) -> str:
    """Map HCPCS code to one of 6 workflow categories. Returns category name or 'Other'."""
    return _CODE_TO_CATEGORY.get(code, "Other")


def build_peer_cohort(
    billing_data: list[dict], min_services: int = 100
) -> dict[str, list[dict]]:
    """Group by NPI, filter to individual providers with >= min_services total."""
    by_npi: dict[str, list[dict]] = {}
    for row in billing_data:
        if row.get("Rndrng_Prvdr_Ent_Cd", "I") != "I":
            continue
        by_npi.setdefault(row["Rndrng_NPI"], []).append(row)

    return {
        npi: rows
        for npi, rows in by_npi.items()
        if get_provider_total_services(rows) >= min_services
    }


def detect_subspecialist(
    npi: str, nppes_data: list[dict]
) -> tuple[bool, str]:
    """Check NPPES taxonomy for OB-GYN subspecialty codes."""
    for p in nppes_data:
        if p["npi"] == npi:
            tax = p.get("taxonomy_code", "")
            if tax in SUBSPECIALTY_CODES:
                return True, SUBSPECIALTY_CODES[tax]
            return False, ""
    return False, ""


def compute_percentile(value: float, distribution: list[float]) -> float:
    """Return percentile rank (0.0-1.0) of value within sorted distribution."""
    if not distribution:
        return 0.5
    sorted_dist = sorted(distribution)
    count_below = sum(1 for v in sorted_dist if v < value)
    count_equal = sum(1 for v in sorted_dist if v == value)
    return (count_below + count_equal * 0.5) / len(sorted_dist)
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `pytest tests/test_utilization_scoring.py -v -k "not test_insert and not test_utilization_scores_table"`
Expected: All utility tests pass

- [ ] **Step 5: Commit**

```bash
git add pipeline/utilization_common.py tests/test_utilization_scoring.py
git commit -m "feat: add shared utilities for utilization scoring"
```

---

## Task 3: CMS Physician Adapter

**Files:**
- Create: `pipeline/adapters/cms_physician.py`
- Test: `tests/test_utilization_scoring.py`

- [ ] **Step 1: Write failing tests for the adapter**

Append to `tests/test_utilization_scoring.py`:

```python
from pipeline.adapters.cms_physician import CMSPhysicianAdapter


def test_cms_adapter_get_provider_billing():
    adapter = CMSPhysicianAdapter()
    data = [
        {"Rndrng_NPI": "111", "HCPCS_Cd": "99213", "Tot_Srvcs": "100"},
        {"Rndrng_NPI": "111", "HCPCS_Cd": "99214", "Tot_Srvcs": "50"},
        {"Rndrng_NPI": "222", "HCPCS_Cd": "99213", "Tot_Srvcs": "80"},
    ]
    grouped = adapter.get_provider_billing(data)
    assert len(grouped) == 2
    assert len(grouped["111"]) == 2
    assert len(grouped["222"]) == 1


def test_cms_adapter_get_peer_cohort():
    adapter = CMSPhysicianAdapter()
    data = [
        {"Rndrng_NPI": "111", "HCPCS_Cd": "99213", "Tot_Srvcs": "80",
         "Rndrng_Prvdr_Ent_Cd": "I"},
        {"Rndrng_NPI": "111", "HCPCS_Cd": "99214", "Tot_Srvcs": "30",
         "Rndrng_Prvdr_Ent_Cd": "I"},
        {"Rndrng_NPI": "222", "HCPCS_Cd": "99213", "Tot_Srvcs": "40",
         "Rndrng_Prvdr_Ent_Cd": "I"},
    ]
    cohort = adapter.get_peer_cohort(data, min_services=100)
    assert "111" in cohort
    assert "222" not in cohort


def test_cms_adapter_fetch_from_cache(tmp_path):
    import json
    cache_file = tmp_path / "test_cache.json"
    test_data = [
        {"Rndrng_NPI": "111", "HCPCS_Cd": "99213", "Tot_Srvcs": "100",
         "Rndrng_Prvdr_Ent_Cd": "I"},
    ]
    cache_file.write_text(json.dumps(test_data))
    adapter = CMSPhysicianAdapter(cache_path=str(cache_file))
    result = adapter.fetch(force_refresh=False)
    assert len(result) == 1
    assert result[0]["Rndrng_NPI"] == "111"
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `pytest tests/test_utilization_scoring.py::test_cms_adapter_get_provider_billing -v`
Expected: FAIL — `ImportError`

- [ ] **Step 3: Implement cms_physician.py**

Create `pipeline/adapters/cms_physician.py`:

```python
"""CMS Medicare Physician & Other Practitioners adapter.

Fetches per-NPI, per-HCPCS billing data from the CMS data.cms.gov API.
Caches results to avoid re-fetching on every pipeline run.
"""

import json
import logging
import os
from datetime import datetime, timezone
from urllib.parse import quote

import requests

from pipeline.utilization_common import build_peer_cohort

logger = logging.getLogger(__name__)

DEFAULT_CACHE_PATH = "data/sources/cms_ma_obgyn_billing.json"


class CMSPhysicianAdapter:
    name = "cms_physician"
    DATASET_UUID = "92396110-2aed-4d63-a6a2-5d6207d46a29"
    API_BASE = "https://data.cms.gov/data-api/v1/dataset"

    def __init__(self, cache_path: str = DEFAULT_CACHE_PATH):
        self.cache_path = cache_path

    def fetch(
        self,
        state: str = "MA",
        specialty: str = "Obstetrics & Gynecology",
        force_refresh: bool = False,
    ) -> list[dict]:
        """Fetch billing data from CMS API or load from cache."""
        if not force_refresh and os.path.exists(self.cache_path):
            logger.info("Loading CMS billing data from cache: %s", self.cache_path)
            with open(self.cache_path, "r", encoding="utf-8") as f:
                return json.load(f)

        logger.info("Fetching CMS billing data from API for %s %s...", state, specialty)
        url = (
            f"{self.API_BASE}/{self.DATASET_UUID}/data"
            f"?size=5000&offset=0"
            f"&filter%5BRndrng_Prvdr_State_Abrvtn%5D={quote(state)}"
            f"&filter%5BRndrng_Prvdr_Type%5D={quote(specialty)}"
        )
        resp = requests.get(url, timeout=60)
        resp.raise_for_status()
        data = resp.json()

        os.makedirs(os.path.dirname(self.cache_path) or ".", exist_ok=True)
        with open(self.cache_path, "w", encoding="utf-8") as f:
            json.dump(data, f)
        logger.info("Cached %d records to %s", len(data), self.cache_path)

        return data

    def get_provider_billing(self, data: list[dict]) -> dict[str, list[dict]]:
        """Group raw CMS rows by NPI."""
        by_npi: dict[str, list[dict]] = {}
        for row in data:
            by_npi.setdefault(row["Rndrng_NPI"], []).append(row)
        return by_npi

    def get_peer_cohort(
        self, data: list[dict], min_services: int = 100
    ) -> dict[str, list[dict]]:
        """Filter to individual providers with >= min_services."""
        return build_peer_cohort(data, min_services)
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `pytest tests/test_utilization_scoring.py -v -k "cms_adapter"`
Expected: 3 passed

- [ ] **Step 5: Commit**

```bash
git add pipeline/adapters/cms_physician.py tests/test_utilization_scoring.py
git commit -m "feat: add CMS Physician adapter with API fetch and caching"
```

---

## Task 4: Peer Comparison Scoring (Dimension 2)

**Files:**
- Create: `pipeline/peer_comparison.py`
- Test: `tests/test_utilization_scoring.py`

- [ ] **Step 1: Write failing tests**

Append to `tests/test_utilization_scoring.py`:

```python
from pipeline.peer_comparison import score_peer_comparison, build_reference_set


def _make_billing(npi, codes_with_services):
    """Helper: build billing rows for one provider."""
    return [
        {"Rndrng_NPI": npi, "HCPCS_Cd": code, "Tot_Srvcs": str(svc),
         "Tot_Benes": str(svc), "Rndrng_Prvdr_Ent_Cd": "I",
         "Avg_Sbmtd_Chrg": "100", "Avg_Mdcr_Alowd_Amt": "50",
         "Avg_Mdcr_Pymt_Amt": "40"}
        for code, svc in codes_with_services
    ]


def test_build_reference_set():
    # 3 providers, threshold 50% prevalence
    cohort = {
        "A": _make_billing("A", [("99213", 100), ("99214", 50), ("G0101", 30)]),
        "B": _make_billing("B", [("99213", 80), ("G0101", 20)]),
        "C": _make_billing("C", [("99213", 60), ("99214", 40), ("76830", 10)]),
    }
    ref = build_reference_set(cohort, min_prevalence=0.5)
    assert "99213" in ref  # 3/3 = 100%
    assert "G0101" in ref  # 2/3 = 67%
    assert "99214" in ref  # 2/3 = 67%
    assert "76830" not in ref  # 1/3 = 33% < 50%


def test_score_peer_comparison_full_scope():
    cohort = {
        "A": _make_billing("A", [
            ("99213", 100), ("99214", 50), ("G0101", 30), ("Q0091", 20),
            ("76830", 15), ("58558", 10),
        ]),
        "B": _make_billing("B", [
            ("99213", 80), ("99214", 40), ("G0101", 25), ("Q0091", 15),
            ("76830", 12), ("58558", 8),
        ]),
    }
    results = score_peer_comparison(cohort)
    assert "A" in results
    assert 0 <= results["A"]["score"] <= 100
    assert "code_coverage" in results["A"]
    assert "category_coverage" in results["A"]
    assert "volume_concordance" in results["A"]


def test_score_peer_comparison_narrow_provider():
    cohort = {
        "A": _make_billing("A", [
            ("99213", 100), ("99214", 50), ("G0101", 30), ("Q0091", 20),
            ("76830", 15), ("58558", 10),
        ]),
        "B": _make_billing("B", [("99213", 80)]),  # only 1 code
    }
    results = score_peer_comparison(cohort)
    assert results["B"]["score"] < results["A"]["score"]
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `pytest tests/test_utilization_scoring.py::test_build_reference_set -v`
Expected: FAIL — `ModuleNotFoundError`

- [ ] **Step 3: Implement peer_comparison.py**

Create `pipeline/peer_comparison.py`:

```python
"""Dimension 2: Peer Comparison Score.

Compares each provider's HCPCS billing against a reference code set
built from the peer cohort. Three metrics: code coverage (40%),
category coverage (30%), volume concordance (30%).
"""

from collections import Counter
from pipeline.utilization_common import (
    classify_hcpcs,
    get_provider_total_services,
    HCPCS_CATEGORIES,
)


def build_reference_set(
    cohort: dict[str, list[dict]], min_prevalence: float = 0.05
) -> set[str]:
    """Build reference code set from codes billed by >= min_prevalence of providers."""
    code_provider_counts: Counter = Counter()
    for npi, rows in cohort.items():
        codes = set(r["HCPCS_Cd"] for r in rows)
        for code in codes:
            code_provider_counts[code] += 1

    n_providers = len(cohort)
    return {
        code
        for code, count in code_provider_counts.items()
        if count / n_providers >= min_prevalence
    }


def _get_provider_codes(rows: list[dict]) -> set[str]:
    return set(r["HCPCS_Cd"] for r in rows)


def _get_provider_categories(rows: list[dict]) -> set[str]:
    return set(classify_hcpcs(r["HCPCS_Cd"]) for r in rows) - {"Other"}


def _compute_volume_rates(rows: list[dict]) -> dict[str, float]:
    """Compute service rate per code: code_services / total_services."""
    total = get_provider_total_services(rows)
    if total == 0:
        return {}
    return {
        r["HCPCS_Cd"]: int(float(r["Tot_Srvcs"])) / total for r in rows
    }


def score_peer_comparison(
    cohort: dict[str, list[dict]],
) -> dict[str, dict]:
    """Score all providers in the cohort. Returns {npi: result_dict}."""
    reference_set = build_reference_set(cohort, min_prevalence=0.05)
    if not reference_set:
        return {npi: _empty_result() for npi in cohort}

    n_categories = len(HCPCS_CATEGORIES)  # 6

    # Compute peer median rates for volume concordance
    all_rates: dict[str, list[float]] = {}
    for npi, rows in cohort.items():
        rates = _compute_volume_rates(rows)
        for code in reference_set:
            all_rates.setdefault(code, []).append(rates.get(code, 0.0))

    peer_medians: dict[str, float] = {}
    for code, rate_list in all_rates.items():
        sorted_rates = sorted(rate_list)
        mid = len(sorted_rates) // 2
        peer_medians[code] = (
            sorted_rates[mid]
            if len(sorted_rates) % 2 == 1
            else (sorted_rates[mid - 1] + sorted_rates[mid]) / 2
        )

    results = {}
    for npi, rows in cohort.items():
        provider_codes = _get_provider_codes(rows)
        provider_categories = _get_provider_categories(rows)
        provider_rates = _compute_volume_rates(rows)

        # Metric 1: Code Coverage (40%)
        matched = provider_codes & reference_set
        code_coverage = len(matched) / len(reference_set) * 100

        # Metric 2: Category Coverage (30%)
        category_coverage = len(provider_categories) / n_categories * 100

        # Metric 3: Volume Concordance (30%)
        deviations = []
        for code in matched:
            if code in peer_medians and peer_medians[code] > 0:
                dev = abs(provider_rates.get(code, 0.0) - peer_medians[code])
                deviations.append(dev)
        mean_dev = sum(deviations) / len(deviations) if deviations else 0.0
        volume_concordance = max(0.0, 100.0 - mean_dev * 100.0)

        score = (
            code_coverage * 0.40
            + category_coverage * 0.30
            + volume_concordance * 0.30
        )

        results[npi] = {
            "score": round(score, 1),
            "code_coverage": round(code_coverage, 1),
            "category_coverage": round(category_coverage, 1),
            "volume_concordance": round(volume_concordance, 1),
            "codes_matched": len(matched),
            "reference_set_size": len(reference_set),
            "categories_covered": len(provider_categories),
            "peer_cohort_size": len(cohort),
        }

    return results


def _empty_result() -> dict:
    return {
        "score": 50.0, "code_coverage": 0.0, "category_coverage": 0.0,
        "volume_concordance": 50.0, "codes_matched": 0, "reference_set_size": 0,
        "categories_covered": 0, "peer_cohort_size": 0,
    }
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `pytest tests/test_utilization_scoring.py -v -k "peer_comparison or reference_set"`
Expected: 3 passed

- [ ] **Step 5: Commit**

```bash
git add pipeline/peer_comparison.py tests/test_utilization_scoring.py
git commit -m "feat: add peer comparison scoring (Dimension 2)"
```

---

## Task 5: Volume Adequacy Scoring (Dimension 3)

**Files:**
- Create: `pipeline/volume_adequacy.py`
- Test: `tests/test_utilization_scoring.py`

- [ ] **Step 1: Write failing tests**

Append to `tests/test_utilization_scoring.py`:

```python
from pipeline.volume_adequacy import score_volume_adequacy, VOLUME_CATEGORIES


def test_volume_categories_defined():
    assert len(VOLUME_CATEGORIES) == 10
    assert "Colposcopy" in VOLUME_CATEGORIES
    assert "Obstetric Deliveries" in VOLUME_CATEGORIES


def test_volume_adequacy_all_ok():
    cohort = {
        "A": _make_billing("A", [("G0101", 100), ("57452", 30), ("58558", 20)]),
        "B": _make_billing("B", [("G0101", 80), ("57452", 25), ("58558", 15)]),
    }
    results = score_volume_adequacy(cohort)
    # Both providers have adequate volume in detected categories
    assert results["A"]["score"] == 100.0
    assert results["A"]["ok_count"] == results["A"]["detected_count"]


def test_volume_adequacy_trace_billing():
    cohort = {
        "A": _make_billing("A", [("G0101", 100), ("57452", 30)]),
        "B": _make_billing("B", [("G0101", 80), ("57452", 30)]),
        "C": _make_billing("C", [("G0101", 90), ("57452", 2)]),  # trace colposcopy
    }
    results = score_volume_adequacy(cohort)
    assert results["C"]["score"] < 100.0
    assert results["C"]["flag_count"] >= 1


def test_volume_adequacy_no_detected():
    cohort = {
        "A": _make_billing("A", [("99999", 100)]),  # code not in any volume category
    }
    results = score_volume_adequacy(cohort)
    assert results["A"]["score"] == 50.0  # neutral fallback
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `pytest tests/test_utilization_scoring.py::test_volume_categories_defined -v`
Expected: FAIL — `ModuleNotFoundError`

- [ ] **Step 3: Implement volume_adequacy.py**

Create `pipeline/volume_adequacy.py`:

```python
"""Dimension 3: Volume Adequacy Score.

Detects trace billing — providers who bill 1-2 claims in a clinical category,
suggesting they listed a service without meaningfully practicing it.
"""

from pipeline.utilization_common import get_provider_total_services

VOLUME_CATEGORIES = {
    "Obstetric Deliveries": ["59400", "59410", "59510", "59610"],
    "Antepartum Surveillance": ["59025", "76818", "59426"],
    "OB Ultrasound": ["76801", "76805", "76811", "76815", "76816"],
    "Transvaginal Ultrasound": ["76817", "76830"],
    "Colposcopy": ["57452", "57454", "57455", "57460"],
    "Endometrial Biopsy": ["58100"],
    "Hysteroscopy": ["58558", "58559", "58560", "58563"],
    "Laparoscopic GYN Surgery": ["58661", "58662", "58670", "58671"],
    "Contraceptive Procedures": ["58300", "58301", "11982", "11983"],
    "Cervical/Vaginal Screening": ["G0101", "Q0091", "88175"],
}


def _get_category_services(rows: list[dict], codes: list[str]) -> int:
    """Sum services for a set of HCPCS codes from a provider's billing rows."""
    return sum(
        int(float(r["Tot_Srvcs"]))
        for r in rows
        if r["HCPCS_Cd"] in codes
    )


def _compute_peer_medians(
    cohort: dict[str, list[dict]],
) -> dict[str, float]:
    """Compute median service count per volume category across the peer cohort."""
    category_volumes: dict[str, list[int]] = {cat: [] for cat in VOLUME_CATEGORIES}

    for npi, rows in cohort.items():
        for cat, codes in VOLUME_CATEGORIES.items():
            vol = _get_category_services(rows, codes)
            if vol > 0:
                category_volumes[cat].append(vol)

    medians = {}
    for cat, volumes in category_volumes.items():
        if volumes:
            s = sorted(volumes)
            mid = len(s) // 2
            medians[cat] = s[mid] if len(s) % 2 == 1 else (s[mid - 1] + s[mid]) / 2
        else:
            medians[cat] = 0.0
    return medians


def score_volume_adequacy(
    cohort: dict[str, list[dict]],
) -> dict[str, dict]:
    """Score all providers for volume adequacy. Returns {npi: result_dict}."""
    peer_medians = _compute_peer_medians(cohort)

    results = {}
    for npi, rows in cohort.items():
        categories = []
        detected_count = 0
        ok_count = 0
        flag_count = 0

        for cat, codes in VOLUME_CATEGORIES.items():
            vol = _get_category_services(rows, codes)
            median = peer_medians.get(cat, 0.0)
            floor = median / 3.0 if median > 0 else 0.0

            if vol == 0:
                state = "not_detected"
            elif floor == 0 or vol >= floor:
                state = "ok"
                detected_count += 1
                ok_count += 1
            else:
                state = "flag"
                detected_count += 1
                flag_count += 1

            categories.append({
                "name": cat,
                "state": state,
                "volume": vol,
                "floor": round(floor, 1),
            })

        if detected_count == 0:
            score = 50.0
        else:
            score = ok_count / detected_count * 100.0

        results[npi] = {
            "score": round(score, 1),
            "detected_count": detected_count,
            "ok_count": ok_count,
            "flag_count": flag_count,
            "not_detected_count": len(VOLUME_CATEGORIES) - detected_count,
            "categories": categories,
        }

    return results
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `pytest tests/test_utilization_scoring.py -v -k "volume"`
Expected: 4 passed

- [ ] **Step 5: Commit**

```bash
git add pipeline/volume_adequacy.py tests/test_utilization_scoring.py
git commit -m "feat: add volume adequacy scoring (Dimension 3)"
```

---

## Task 6: Payer Diversity Scoring (Dimension 4)

**Files:**
- Create: `pipeline/payer_diversity.py`
- Test: `tests/test_utilization_scoring.py`

- [ ] **Step 1: Write failing tests**

Append to `tests/test_utilization_scoring.py`:

```python
from pipeline.payer_diversity import score_payer_diversity


def test_payer_diversity_dual_payer():
    cohort = {
        "A": _make_billing("A", [
            ("99213", 100), ("99214", 50), ("G0101", 30), ("76830", 15),
            ("58558", 10), ("59400", 5),
        ]),
    }
    nppes_npis = {"A", "B", "C"}  # A is in NPPES → dual-payer proxy
    results = score_payer_diversity(cohort, nppes_npis)
    assert results["A"]["score"] > 50.0
    assert results["A"]["is_single_payer"] is False


def test_payer_diversity_single_payer_medicare():
    cohort = {
        "X": _make_billing("X", [("99213", 100)]),
    }
    nppes_npis = {"Y", "Z"}  # X is NOT in NPPES
    results = score_payer_diversity(cohort, nppes_npis)
    assert results["X"]["score"] == 50.0
    assert results["X"]["is_single_payer"] is True


def test_payer_diversity_p90_cap():
    # Provider with 6/6 categories should score 100 (above p90)
    cohort = {
        "A": _make_billing("A", [
            ("99213", 100), ("59400", 10), ("59025", 5),
            ("76830", 15), ("58558", 10), ("G0101", 30),
        ]),
        "B": _make_billing("B", [("99213", 80), ("G0101", 20)]),
    }
    nppes_npis = {"A", "B"}
    results = score_payer_diversity(cohort, nppes_npis)
    assert results["A"]["score"] >= results["B"]["score"]
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `pytest tests/test_utilization_scoring.py::test_payer_diversity_dual_payer -v`
Expected: FAIL — `ModuleNotFoundError`

- [ ] **Step 3: Implement payer_diversity.py**

Create `pipeline/payer_diversity.py`:

```python
"""Dimension 4: Payer Diversity Score.

Measures Medicare/Medicaid cross-payer presence using NPPES registry
as a proxy for Medicaid participation. Providers appearing in both
CMS Medicare billing AND NPPES are assumed dual-payer.
"""

from pipeline.utilization_common import classify_hcpcs, compute_percentile, HCPCS_CATEGORIES


def _count_medicare_categories(rows: list[dict]) -> int:
    """Count how many of the 6 workflow categories a provider bills in."""
    cats = set()
    for r in rows:
        cat = classify_hcpcs(r["HCPCS_Cd"])
        if cat != "Other":
            cats.add(cat)
    return len(cats)


def score_payer_diversity(
    cohort: dict[str, list[dict]],
    nppes_npis: set[str],
) -> dict[str, dict]:
    """Score payer diversity for all providers. Returns {npi: result_dict}."""
    n_categories = len(HCPCS_CATEGORIES)  # 6

    # Compute category overlap for all dual-payer providers to find p90
    overlaps = []
    for npi, rows in cohort.items():
        if npi in nppes_npis:
            cat_count = _count_medicare_categories(rows)
            overlaps.append(cat_count / n_categories)

    if overlaps:
        sorted_overlaps = sorted(overlaps)
        p90_idx = int(len(sorted_overlaps) * 0.90)
        p90_idx = min(p90_idx, len(sorted_overlaps) - 1)
        peer_p90 = sorted_overlaps[p90_idx]
    else:
        peer_p90 = 0.70  # default fallback

    if peer_p90 < 0.10:
        peer_p90 = 0.10  # floor to avoid division issues

    results = {}
    for npi, rows in cohort.items():
        if npi in nppes_npis:
            # Dual-payer proxy: in both CMS Medicare and NPPES
            cat_count = _count_medicare_categories(rows)
            category_overlap = cat_count / n_categories
            score = min(category_overlap / peer_p90, 1.0) * 100.0
            results[npi] = {
                "score": round(score, 1),
                "is_single_payer": False,
                "single_payer_type": None,
                "category_overlap": round(category_overlap, 3),
                "categories_count": cat_count,
                "peer_p90": round(peer_p90, 3),
            }
        else:
            # Not in NPPES OB-GYN list — single-payer or unconfirmed
            results[npi] = {
                "score": 50.0,
                "is_single_payer": True,
                "single_payer_type": "medicare",
                "category_overlap": 0.0,
                "categories_count": 0,
                "peer_p90": round(peer_p90, 3),
            }

    return results
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `pytest tests/test_utilization_scoring.py -v -k "payer_diversity"`
Expected: 3 passed

- [ ] **Step 5: Commit**

```bash
git add pipeline/payer_diversity.py tests/test_utilization_scoring.py
git commit -m "feat: add payer diversity scoring (Dimension 4)"
```

---

## Task 7: Billing Quality Scoring (Dimension 5)

**Files:**
- Create: `pipeline/billing_quality.py`
- Test: `tests/test_utilization_scoring.py`

- [ ] **Step 1: Write failing tests**

Append to `tests/test_utilization_scoring.py`:

```python
from pipeline.billing_quality import score_billing_quality


def test_billing_quality_normal_provider():
    cohort = {
        "A": [
            {"Rndrng_NPI": "A", "HCPCS_Cd": "99213", "Tot_Srvcs": "200",
             "Tot_Benes": "180", "Rndrng_Prvdr_Ent_Cd": "I",
             "Avg_Sbmtd_Chrg": "150", "Avg_Mdcr_Alowd_Amt": "80",
             "Avg_Mdcr_Pymt_Amt": "65"},
            {"Rndrng_NPI": "A", "HCPCS_Cd": "99214", "Tot_Srvcs": "100",
             "Tot_Benes": "90", "Rndrng_Prvdr_Ent_Cd": "I",
             "Avg_Sbmtd_Chrg": "200", "Avg_Mdcr_Alowd_Amt": "110",
             "Avg_Mdcr_Pymt_Amt": "90"},
            {"Rndrng_NPI": "A", "HCPCS_Cd": "G0101", "Tot_Srvcs": "50",
             "Tot_Benes": "50", "Rndrng_Prvdr_Ent_Cd": "I",
             "Avg_Sbmtd_Chrg": "80", "Avg_Mdcr_Alowd_Amt": "45",
             "Avg_Mdcr_Pymt_Amt": "35"},
            {"Rndrng_NPI": "A", "HCPCS_Cd": "Q0091", "Tot_Srvcs": "45",
             "Tot_Benes": "45", "Rndrng_Prvdr_Ent_Cd": "I",
             "Avg_Sbmtd_Chrg": "50", "Avg_Mdcr_Alowd_Amt": "28",
             "Avg_Mdcr_Pymt_Amt": "22"},
        ],
        "B": [
            {"Rndrng_NPI": "B", "HCPCS_Cd": "99213", "Tot_Srvcs": "180",
             "Tot_Benes": "160", "Rndrng_Prvdr_Ent_Cd": "I",
             "Avg_Sbmtd_Chrg": "145", "Avg_Mdcr_Alowd_Amt": "78",
             "Avg_Mdcr_Pymt_Amt": "63"},
            {"Rndrng_NPI": "B", "HCPCS_Cd": "99214", "Tot_Srvcs": "120",
             "Tot_Benes": "100", "Rndrng_Prvdr_Ent_Cd": "I",
             "Avg_Sbmtd_Chrg": "195", "Avg_Mdcr_Alowd_Amt": "108",
             "Avg_Mdcr_Pymt_Amt": "88"},
            {"Rndrng_NPI": "B", "HCPCS_Cd": "G0101", "Tot_Srvcs": "40",
             "Tot_Benes": "40", "Rndrng_Prvdr_Ent_Cd": "I",
             "Avg_Sbmtd_Chrg": "78", "Avg_Mdcr_Alowd_Amt": "44",
             "Avg_Mdcr_Pymt_Amt": "34"},
        ],
    }
    results = score_billing_quality(cohort)
    assert "A" in results
    assert 0 <= results["A"]["score"] <= 100
    assert "charge_score" in results["A"]
    assert "ratio_score" in results["A"]
    assert "charge_ratio" in results["A"]
    assert "triggered_red_flags" in results["A"]


def test_billing_quality_upcoding_detected():
    # Provider with heavy 99215 usage should trigger R1
    cohort = {
        "A": [
            {"Rndrng_NPI": "A", "HCPCS_Cd": "99215", "Tot_Srvcs": "300",
             "Tot_Benes": "250", "Rndrng_Prvdr_Ent_Cd": "I",
             "Avg_Sbmtd_Chrg": "300", "Avg_Mdcr_Alowd_Amt": "160",
             "Avg_Mdcr_Pymt_Amt": "130"},
            {"Rndrng_NPI": "A", "HCPCS_Cd": "99213", "Tot_Srvcs": "50",
             "Tot_Benes": "45", "Rndrng_Prvdr_Ent_Cd": "I",
             "Avg_Sbmtd_Chrg": "150", "Avg_Mdcr_Alowd_Amt": "80",
             "Avg_Mdcr_Pymt_Amt": "65"},
        ],
        "B": [
            {"Rndrng_NPI": "B", "HCPCS_Cd": "99213", "Tot_Srvcs": "200",
             "Tot_Benes": "180", "Rndrng_Prvdr_Ent_Cd": "I",
             "Avg_Sbmtd_Chrg": "150", "Avg_Mdcr_Alowd_Amt": "80",
             "Avg_Mdcr_Pymt_Amt": "65"},
        ],
    }
    results = score_billing_quality(cohort)
    assert "R1" in results["A"]["triggered_red_flags"]


def test_billing_quality_single_code_dominance():
    # Provider billing >60% from one code → R3
    cohort = {
        "A": [
            {"Rndrng_NPI": "A", "HCPCS_Cd": "99213", "Tot_Srvcs": "500",
             "Tot_Benes": "400", "Rndrng_Prvdr_Ent_Cd": "I",
             "Avg_Sbmtd_Chrg": "150", "Avg_Mdcr_Alowd_Amt": "80",
             "Avg_Mdcr_Pymt_Amt": "65"},
            {"Rndrng_NPI": "A", "HCPCS_Cd": "G0101", "Tot_Srvcs": "20",
             "Tot_Benes": "20", "Rndrng_Prvdr_Ent_Cd": "I",
             "Avg_Sbmtd_Chrg": "80", "Avg_Mdcr_Alowd_Amt": "45",
             "Avg_Mdcr_Pymt_Amt": "35"},
        ],
    }
    results = score_billing_quality(cohort)
    assert "R3" in results["A"]["triggered_red_flags"]
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `pytest tests/test_utilization_scoring.py::test_billing_quality_normal_provider -v`
Expected: FAIL — `ModuleNotFoundError`

- [ ] **Step 3: Implement billing_quality.py**

Create `pipeline/billing_quality.py`:

```python
"""Dimension 5: Billing Quality Score.

Evaluates charge-to-allowed ratios, E/M code distribution, green/red flag
ratios, and billing consistency checks. Composite = charge_score * 0.35 +
ratio_score * 0.65.
"""

from pipeline.utilization_common import (
    classify_hcpcs,
    compute_percentile,
    get_provider_total_services,
)


def _get_code_services(rows: list[dict], code: str) -> int:
    return sum(int(float(r["Tot_Srvcs"])) for r in rows if r["HCPCS_Cd"] == code)


def _get_codes_services(rows: list[dict], codes: list[str]) -> int:
    return sum(int(float(r["Tot_Srvcs"])) for r in rows if r["HCPCS_Cd"] in codes)


def _compute_charge_ratio(rows: list[dict]) -> float | None:
    """Weighted charge-to-allowed ratio across all codes."""
    total_charges = 0.0
    total_allowed = 0.0
    for r in rows:
        srvcs = int(float(r["Tot_Srvcs"]))
        charge = float(r.get("Avg_Sbmtd_Chrg", 0))
        allowed = float(r.get("Avg_Mdcr_Alowd_Amt", 0))
        total_charges += charge * srvcs
        total_allowed += allowed * srvcs
    if total_allowed == 0:
        return None
    return total_charges / total_allowed


def _score_charge(ratio: float | None, all_ratios: list[float]) -> tuple[int, str]:
    """3-band charge scoring. Returns (score, band)."""
    if ratio is None or not all_ratios:
        return 50, "unknown"
    sorted_r = sorted(all_ratios)
    n = len(sorted_r)
    p10 = sorted_r[int(n * 0.10)] if n > 10 else sorted_r[0]
    p25 = sorted_r[int(n * 0.25)] if n > 4 else sorted_r[0]
    p75 = sorted_r[int(n * 0.75)] if n > 4 else sorted_r[-1]
    p90 = sorted_r[int(n * 0.90)] if n > 10 else sorted_r[-1]

    if p25 <= ratio <= p75:
        return 100, "normal"
    elif p10 <= ratio <= p90:
        return 70, "elevated"
    else:
        return 40, "outlier"


def _evaluate_checks(rows: list[dict], total_services: int, all_charge_p95: float | None):
    """Run green flags, red flags, and consistency checks. Returns (green, red, neutral, flags)."""
    green = 0
    red = 0
    neutral = 0
    triggered_flags = []

    em_established = ["99213", "99214", "99215"]
    em_new = ["99203", "99204", "99205"]

    svc_99213 = _get_code_services(rows, "99213")
    svc_99214 = _get_code_services(rows, "99214")
    svc_99215 = _get_code_services(rows, "99215")
    svc_99203 = _get_code_services(rows, "99203")
    svc_99204 = _get_code_services(rows, "99204")
    svc_99205 = _get_code_services(rows, "99205")
    svc_g0101 = _get_code_services(rows, "G0101")
    svc_q0091 = _get_code_services(rows, "Q0091")
    svc_us = _get_codes_services(rows, ["76830", "76856", "76857"])
    total_em = _get_codes_services(rows, em_established + em_new)

    # --- GREEN FLAGS ---

    # G1: Screening-to-visit ratio (0.08-0.50)
    screening = svc_g0101 + svc_q0091
    em_est_total = svc_99213 + svc_99214 + svc_99215
    if em_est_total >= 5 and screening > 0:
        ratio = screening / em_est_total
        if 0.08 <= ratio <= 0.50:
            green += 1
        else:
            red += 1
            if ratio > 0.50:
                triggered_flags.append("G1_high")
    else:
        neutral += 1

    # G2: E/M complexity balance — 99214 / (99213+99214) in 0.30-0.70
    denom_g2 = svc_99213 + svc_99214
    if denom_g2 >= 5:
        ratio = svc_99214 / denom_g2
        if 0.30 <= ratio <= 0.70:
            green += 1
        else:
            red += 1
    else:
        neutral += 1

    # G3: New patient breadth — distinct new E/M codes >= 2
    new_codes = sum(1 for c in em_new if _get_code_services(rows, c) > 0)
    if new_codes >= 2:
        green += 1
    elif new_codes == 0:
        neutral += 1
    else:
        red += 1

    # G4: Ultrasound-to-visit ratio (0.02-0.30)
    if total_em >= 5 and svc_us > 0:
        ratio = svc_us / total_em
        if 0.02 <= ratio <= 0.30:
            green += 1
        else:
            red += 1
    else:
        neutral += 1

    # G5: Procedure diversity — distinct procedure codes / total distinct codes (0.15-0.60)
    all_codes = set(r["HCPCS_Cd"] for r in rows)
    proc_codes = {c for c in all_codes if classify_hcpcs(c) in ("GYN Procedures", "Ultrasound")}
    if len(all_codes) >= 3:
        ratio = len(proc_codes) / len(all_codes)
        if 0.15 <= ratio <= 0.60:
            green += 1
        else:
            neutral += 1  # not necessarily red — just not a green signal
    else:
        neutral += 1

    # --- RED FLAGS ---

    # R1: E/M upcoding — 99215 / (99213+99214+99215) > 0.40
    denom_r1 = svc_99213 + svc_99214 + svc_99215
    if denom_r1 >= 5:
        ratio = svc_99215 / denom_r1
        if ratio > 0.40:
            red += 1
            triggered_flags.append("R1")
        else:
            green += 1
    else:
        neutral += 1

    # R2: New patient upcoding — 99205 / (99203+99204+99205) > 0.50
    denom_r2 = svc_99203 + svc_99204 + svc_99205
    if denom_r2 >= 5:
        ratio = svc_99205 / denom_r2
        if ratio > 0.50:
            red += 1
            triggered_flags.append("R2")
        else:
            green += 1
    else:
        neutral += 1

    # R3: Single-code dominance — max code services / total > 0.60
    if total_services > 0:
        max_code_svc = max(int(float(r["Tot_Srvcs"])) for r in rows)
        if max_code_svc / total_services > 0.60:
            red += 1
            triggered_flags.append("R3")
        else:
            green += 1
    else:
        neutral += 1

    # R4: Charge outlier concentration — codes where charge > p95 / total codes > 0.30
    if all_charge_p95 is not None and len(all_codes) >= 3:
        outlier_count = sum(
            1 for r in rows if float(r.get("Avg_Sbmtd_Chrg", 0)) > all_charge_p95
        )
        if outlier_count / len(all_codes) > 0.30:
            red += 1
            triggered_flags.append("R4")
        else:
            green += 1
    else:
        neutral += 1

    # R5: Ultrasound overuse — US services / total > 0.40
    if total_services > 0 and svc_us > 0:
        if svc_us / total_services > 0.40:
            red += 1
            triggered_flags.append("R5")
        else:
            green += 1
    else:
        neutral += 1

    # --- CONSISTENCY CHECKS ---

    # C1: G0101 present → Q0091 should also be present
    if svc_g0101 > 0:
        if svc_q0091 > 0:
            green += 1
        else:
            red += 1
            triggered_flags.append("C1")
    else:
        neutral += 1

    # C2: If 99215 billed, 99213 should also be billed
    if svc_99215 > 0:
        if svc_99213 > 0:
            green += 1
        else:
            red += 1
            triggered_flags.append("C2")
    else:
        neutral += 1

    # C3: If procedures billed, E/M should also be billed
    if proc_codes:
        if total_em > 0:
            green += 1
        else:
            red += 1
            triggered_flags.append("C3")
    else:
        neutral += 1

    return green, red, neutral, triggered_flags


def _compute_em_distribution(rows: list[dict]) -> dict[str, float]:
    """Compute E/M code distribution as fraction of total E/M."""
    em_codes = ["99212", "99213", "99214", "99215", "99203", "99204", "99205"]
    total = _get_codes_services(rows, em_codes)
    if total == 0:
        return {}
    return {
        code: round(_get_code_services(rows, code) / total, 3)
        for code in em_codes
        if _get_code_services(rows, code) > 0
    }


def score_billing_quality(
    cohort: dict[str, list[dict]],
) -> dict[str, dict]:
    """Score billing quality for all providers. Returns {npi: result_dict}."""
    # Compute peer charge ratios for percentile bands
    all_charge_ratios = []
    all_charges = []
    for npi, rows in cohort.items():
        cr = _compute_charge_ratio(rows)
        if cr is not None:
            all_charge_ratios.append(cr)
        for r in rows:
            all_charges.append(float(r.get("Avg_Sbmtd_Chrg", 0)))

    # p95 of charges for R4
    sorted_charges = sorted(all_charges)
    charge_p95 = sorted_charges[int(len(sorted_charges) * 0.95)] if sorted_charges else None

    results = {}
    for npi, rows in cohort.items():
        total_services = get_provider_total_services(rows)
        charge_ratio = _compute_charge_ratio(rows)
        charge_score, charge_band = _score_charge(charge_ratio, all_charge_ratios)

        green, red, neutral, triggered_flags = _evaluate_checks(
            rows, total_services, charge_p95
        )
        total_checks = green + red + neutral
        if total_checks > 0:
            ratio_score = (green * 1.0 + neutral * 0.5 + red * 0.0) / total_checks * 100
        else:
            ratio_score = 50.0

        score = charge_score * 0.35 + ratio_score * 0.65

        results[npi] = {
            "score": round(score, 1),
            "charge_score": charge_score,
            "ratio_score": round(ratio_score, 1),
            "charge_ratio": round(charge_ratio, 2) if charge_ratio else None,
            "charge_band": charge_band,
            "green_count": green,
            "red_count": red,
            "neutral_count": neutral,
            "total_checks": total_checks,
            "triggered_red_flags": triggered_flags,
            "em_distribution": _compute_em_distribution(rows),
        }

    return results
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `pytest tests/test_utilization_scoring.py -v -k "billing_quality"`
Expected: 3 passed

- [ ] **Step 5: Commit**

```bash
git add pipeline/billing_quality.py tests/test_utilization_scoring.py
git commit -m "feat: add billing quality scoring (Dimension 5)"
```

---

## Task 8: Orchestrator — `utilization_scoring.py`

**Files:**
- Create: `pipeline/utilization_scoring.py`
- Test: `tests/test_utilization_scoring.py`

- [ ] **Step 1: Write failing test for orchestrator**

Append to `tests/test_utilization_scoring.py`:

```python
from pipeline.utilization_scoring import score_all_utilization


def test_score_all_utilization(conn):
    billing_data = [
        {"Rndrng_NPI": "111", "HCPCS_Cd": "99213", "Tot_Srvcs": "200",
         "Tot_Benes": "180", "Rndrng_Prvdr_Ent_Cd": "I",
         "Avg_Sbmtd_Chrg": "150", "Avg_Mdcr_Alowd_Amt": "80",
         "Avg_Mdcr_Pymt_Amt": "65",
         "Rndrng_Prvdr_Last_Org_Name": "Smith",
         "Rndrng_Prvdr_First_Name": "Jane"},
        {"Rndrng_NPI": "111", "HCPCS_Cd": "G0101", "Tot_Srvcs": "50",
         "Tot_Benes": "50", "Rndrng_Prvdr_Ent_Cd": "I",
         "Avg_Sbmtd_Chrg": "80", "Avg_Mdcr_Alowd_Amt": "45",
         "Avg_Mdcr_Pymt_Amt": "35",
         "Rndrng_Prvdr_Last_Org_Name": "Smith",
         "Rndrng_Prvdr_First_Name": "Jane"},
    ]
    nppes_data = [{"npi": "111", "taxonomy_code": "207V00000X"}]
    count = score_all_utilization(conn, billing_data, nppes_data, state="MA")
    assert count == 1
    result = get_utilization_score(conn, "111")
    assert result is not None
    assert result["peer_comparison_score"] is not None
    assert result["volume_adequacy_score"] is not None
    assert result["billing_quality_score"] is not None
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_utilization_scoring.py::test_score_all_utilization -v`
Expected: FAIL — `ModuleNotFoundError`

- [ ] **Step 3: Implement utilization_scoring.py**

Create `pipeline/utilization_scoring.py`:

```python
"""Orchestrator: runs all 4 utilization scorers and computes composites."""

import json
import logging

from pipeline.utilization_common import build_peer_cohort, detect_subspecialist
from pipeline.peer_comparison import score_peer_comparison
from pipeline.volume_adequacy import score_volume_adequacy
from pipeline.payer_diversity import score_payer_diversity
from pipeline.billing_quality import score_billing_quality
from pipeline.db import insert_utilization_score, get_entity_score

logger = logging.getLogger(__name__)

OVERALL_WEIGHTS = {
    "acog": 0.30,
    "peer_comparison": 0.20,
    "billing_quality": 0.20,
    "volume_adequacy": 0.15,
    "payer_diversity": 0.15,
}

UTIL_WEIGHTS = {
    "peer_comparison": 0.20,
    "billing_quality": 0.20,
    "volume_adequacy": 0.15,
    "payer_diversity": 0.15,
}


def _compute_utilization_composite(scores: dict[str, float | None]) -> float | None:
    """Weighted average of 4 utilization scores. Returns None if all are None."""
    active = {k: v for k, v in scores.items() if v is not None}
    if not active:
        return None
    weight_sum = sum(UTIL_WEIGHTS[k] for k in active)
    return round(
        sum(v * UTIL_WEIGHTS[k] / weight_sum for k, v in active.items()), 1
    )


def _compute_overall_composite(
    acog_score: float | None, util_scores: dict[str, float | None]
) -> float | None:
    """Weighted average across all 5 dimensions with redistribution."""
    parts = {"acog": acog_score}
    parts.update(util_scores)
    active = {k: v for k, v in parts.items() if v is not None}
    if not active:
        return None
    weight_sum = sum(OVERALL_WEIGHTS[k] for k in active)
    return round(
        sum(v * OVERALL_WEIGHTS[k] / weight_sum for k, v in active.items()), 1
    )


def score_all_utilization(
    conn,
    billing_data: list[dict],
    nppes_data: list[dict],
    state: str = "MA",
) -> int:
    """Run all 4 utilization scorers and write results to DB. Returns count scored."""
    cohort = build_peer_cohort(billing_data, min_services=100)
    if not cohort:
        logger.warning("No providers met minimum volume threshold.")
        return 0

    nppes_npis = {p["npi"] for p in nppes_data}

    # Run all 4 scorers
    peer_results = score_peer_comparison(cohort)
    volume_results = score_volume_adequacy(cohort)
    payer_results = score_payer_diversity(cohort, nppes_npis)
    billing_results = score_billing_quality(cohort)

    # Build provider name lookup from billing data
    names = {}
    for row in billing_data:
        npi = row["Rndrng_NPI"]
        if npi not in names:
            last = row.get("Rndrng_Prvdr_Last_Org_Name", "")
            first = row.get("Rndrng_Prvdr_First_Name", "")
            names[npi] = f"{first} {last}".strip() or npi

    count = 0
    for npi in cohort:
        is_sub, sub_name = detect_subspecialist(npi, nppes_data)
        taxonomy = next(
            (p.get("taxonomy_code", "") for p in nppes_data if p["npi"] == npi), ""
        )

        peer = peer_results.get(npi, {})
        volume = volume_results.get(npi, {})
        payer = payer_results.get(npi, {})
        billing = billing_results.get(npi, {})

        util_scores = {
            "peer_comparison": peer.get("score"),
            "volume_adequacy": volume.get("score"),
            "payer_diversity": payer.get("score"),
            "billing_quality": billing.get("score"),
        }

        util_composite = _compute_utilization_composite(util_scores)

        # Pull ACOG score from entity_scores table if available
        acog_entity = get_entity_score(conn, npi)
        acog_composite = (
            acog_entity["composite_score"]
            if acog_entity and acog_entity.get("composite_score") is not None
            else None
        )

        overall = _compute_overall_composite(acog_composite, util_scores)

        detail = {
            "peer_comparison": peer,
            "volume_adequacy": volume,
            "payer_diversity": payer,
            "billing_quality": billing,
        }

        insert_utilization_score(conn, {
            "npi": npi,
            "provider_name": names.get(npi, npi),
            "taxonomy_code": taxonomy,
            "is_subspecialist": is_sub,
            "state": state,
            "peer_comparison_score": util_scores["peer_comparison"],
            "volume_adequacy_score": util_scores["volume_adequacy"],
            "payer_diversity_score": util_scores["payer_diversity"],
            "billing_quality_score": util_scores["billing_quality"],
            "utilization_composite": util_composite,
            "acog_composite": acog_composite,
            "overall_composite": overall,
            "detail_json": json.dumps(detail),
        })
        count += 1

    return count
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `pytest tests/test_utilization_scoring.py::test_score_all_utilization -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add pipeline/utilization_scoring.py tests/test_utilization_scoring.py
git commit -m "feat: add utilization scoring orchestrator with composite calculations"
```

---

## Task 9: CLI Integration

**Files:**
- Modify: `cli.py`

- [ ] **Step 1: Add `--skip-utilization` and `--refresh-cms` flags to `run` command**

In `cli.py`, modify the `@cli.command()` decorator and function signature for `run`:

```python
@cli.command()
@click.option("--db-path", default=DEFAULT_DB_PATH, show_default=True, help="SQLite DB path")
@click.option("--skip-push", is_flag=True, default=False, help="Skip pushing to Supabase")
@click.option("--export-snapshots", is_flag=True, default=False, help="Export step snapshots")
@click.option("--real-data", is_flag=True, default=False, help="Use real data adapters (DPH PDF, etc.)")
@click.option("--state", default="MA", show_default=True, help="State code (e.g. MA, TX) or ALL")
@click.option("--national-only", is_flag=True, default=False, help="Only run national adapters")
@click.option("--skip-utilization", is_flag=True, default=False, help="Skip utilization scoring (Dimensions 2-5)")
@click.option("--refresh-cms", is_flag=True, default=False, help="Force re-fetch CMS billing data from API")
def run(db_path, skip_push, export_snapshots, real_data, state, national_only, skip_utilization, refresh_cms):
```

- [ ] **Step 2: Add Step 5 utilization scoring block**

Add after the existing Step 4b block (after `click.echo(f"  {len(provider_scores)} provider scores computed")`), before the state status recording:

```python
    # --- Step 5: Utilization scoring ---
    if not skip_utilization:
        click.echo("Step 5: Computing utilization scores...")
        try:
            from pipeline.adapters.cms_physician import CMSPhysicianAdapter
            from pipeline.utilization_scoring import score_all_utilization

            cms_adapter = CMSPhysicianAdapter()
            billing_data = cms_adapter.fetch(state=state, force_refresh=refresh_cms)
            click.echo(f"  [cms_physician] {len(billing_data)} billing records loaded")

            util_count = score_all_utilization(
                conn, billing_data, providers, state=state
            )
            click.echo(f"  {util_count} providers scored across 4 utilization dimensions")
        except Exception as e:
            click.echo(f"  [WARNING] Utilization scoring failed: {e}")
            click.echo("  ACOG scores are unaffected. Continuing...")
    else:
        click.echo("Step 5: Skipped (--skip-utilization)")
```

- [ ] **Step 3: Update `query` command to show utilization scores**

Replace the existing `query` command function body (after fetching `result`) with logic that also checks `utilization_scores`:

```python
    # Check for utilization scores
    util_result = None
    try:
        from pipeline.db import get_utilization_score
        # Try by entity_id (which is the NPI for providers)
        util_result = get_utilization_score(conn, entity_id)
        if util_result is None and result.get("entity_type") == "provider":
            # Try name search
            util_rows = conn.execute(
                "SELECT * FROM utilization_scores WHERE LOWER(provider_name) LIKE ?",
                (f"%{term.lower()}%",),
            ).fetchall()
            if util_rows:
                util_result = dict(util_rows[0])
    except Exception:
        pass

    conn.close()
```

After the existing domain score output, add:

```python
    if util_result:
        click.echo(f"\nUtilization Scores:")
        click.echo(f"  Overall Composite:   {util_result.get('overall_composite') or 'N/A'}/100")
        click.echo(f"  Peer Comparison:     {util_result.get('peer_comparison_score') or 'N/A'}/100")
        click.echo(f"  Volume Adequacy:     {util_result.get('volume_adequacy_score') or 'N/A'}/100")
        click.echo(f"  Payer Diversity:     {util_result.get('payer_diversity_score') or 'N/A'}/100")
        click.echo(f"  Billing Quality:     {util_result.get('billing_quality_score') or 'N/A'}/100")
```

- [ ] **Step 4: Run existing tests to verify nothing broke**

Run: `pytest tests/ -v --timeout=30`
Expected: All existing tests still pass

- [ ] **Step 5: Commit**

```bash
git add cli.py
git commit -m "feat: integrate utilization scoring into CLI run and query commands"
```

---

## Task 10: Integration Test — Full Pipeline Run

**Files:**
- Test: manual CLI run

- [ ] **Step 1: Run the full pipeline**

```bash
python cli.py run --db-path data/acog_scores_5d.db --skip-push --real-data
```

Expected output (approximate):
```
Step 1: Collecting data...
  [leapfrog] 40 records
  [cms] 10 records
  [cdc_wonder] 30 records
  [real_data] DPH Birth Report adapter enabled
  ...
Step 2: Resolving entity affiliations...
  ...
Step 3: Transforming data...
  ...
Step 4: Scoring facilities...
  ...
Step 4b: Scoring providers...
  ...
Step 5: Computing utilization scores...
  [cms_physician] 2592 billing records loaded
  XXX providers scored across 4 utilization dimensions
Pipeline complete!
```

- [ ] **Step 2: Query a specific provider**

```bash
python cli.py query "Kohli" --db-path data/acog_scores_5d.db
```

Expected: Shows both ACOG domain scores and utilization scores (Peer Comparison, Volume Adequacy, Payer Diversity, Billing Quality, Overall Composite).

- [ ] **Step 3: Run all tests**

```bash
pytest tests/ -v
```

Expected: All tests pass (existing + new utilization tests).

- [ ] **Step 4: Commit the test database**

```bash
git add data/acog_scores_5d.db
git commit -m "feat: first full 5-dimension pipeline run with real CMS data"
```

---

## Task Summary

| Task | What It Builds | Files | Est. Tests |
|---|---|---|---|
| 1 | DB schema | `pipeline/db.py` | 2 |
| 2 | Shared utilities | `pipeline/utilization_common.py` | 12 |
| 3 | CMS adapter | `pipeline/adapters/cms_physician.py` | 3 |
| 4 | Peer comparison | `pipeline/peer_comparison.py` | 3 |
| 5 | Volume adequacy | `pipeline/volume_adequacy.py` | 4 |
| 6 | Payer diversity | `pipeline/payer_diversity.py` | 3 |
| 7 | Billing quality | `pipeline/billing_quality.py` | 3 |
| 8 | Orchestrator | `pipeline/utilization_scoring.py` | 1 |
| 9 | CLI integration | `cli.py` | 0 (manual) |
| 10 | Integration test | — | manual |
