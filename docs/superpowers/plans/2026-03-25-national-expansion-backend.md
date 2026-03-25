# National Expansion Backend — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Expand the ACOG quality scoring pipeline from Massachusetts-only to a multi-state, multi-facility-per-provider system with a pluggable state adapter framework.

**Architecture:** Add a `pipeline/states/` module with a `BaseStateAdapter` interface. Refactor MA-specific code into `pipeline/states/ma/`. Update entity resolution to support multi-facility providers via a `provider_affiliations` table. Update scoring to compute weighted domain-level scores across affiliated facilities. Update CLI with `--state` flag and `add-state` command.

**Tech Stack:** Python 3.11+, SQLite, Supabase, pdfplumber, PyYAML, click

**Spec:** `docs/superpowers/specs/2026-03-25-national-expansion-design.md`

---

## File Structure

```
pipeline/
├── states/
│   ├── __init__.py           # State registry: get_state_adapter(), list_active_states()
│   ├── base.py               # BaseStateAdapter ABC
│   └── ma/
│       ├── __init__.py
│       ├── config.yaml       # MA-specific data source URLs and settings
│       ├── birth_report.py   # Refactored from pipeline/adapters/real_data.py
│       └── medicaid.py       # Refactored from pipeline/adapters/real_data.py
├── entity_resolution.py      # New: multi-facility provider linking + normalization
├── provider_scoring.py       # New: weighted domain-level provider scoring
├── models.py                 # Modified: add state field to MetricRecord
├── push.py                   # Modified: add state, affiliations, state_adapters push
├── transform.py              # Modified: use entity_resolution instead of old linking
├── db.py                     # Modified: add affiliations and state_adapters tables
└── adapters/                 # Unchanged (national adapters)

supabase/
├── schema.sql                # Updated with new tables
└── migrations/
    ├── 001_add_state_columns.sql
    ├── 002_provider_affiliations.sql
    ├── 003_state_adapters.sql
    └── 004_drop_legacy_facility_npi.sql

cli.py                        # Modified: --state flag, add-state, state-status commands

tests/
├── test_state_base.py        # BaseStateAdapter tests
├── test_state_ma.py          # MA adapter tests
├── test_entity_resolution.py # Multi-facility linking tests
├── test_provider_scoring.py  # Weighted provider scoring tests
├── test_cli_states.py        # CLI state commands tests
```

---

## Task 1: Supabase Migrations

**Files:**
- Create: `supabase/migrations/001_add_state_columns.sql`
- Create: `supabase/migrations/002_provider_affiliations.sql`
- Create: `supabase/migrations/003_state_adapters.sql`
- Create: `supabase/migrations/004_drop_legacy_facility_npi.sql`
- Modify: `supabase/schema.sql`

- [ ] **Step 1: Create migration files**

Create `supabase/migrations/001_add_state_columns.sql`:
```sql
ALTER TABLE facilities ADD COLUMN IF NOT EXISTS state TEXT NOT NULL DEFAULT 'MA';
ALTER TABLE providers ADD COLUMN IF NOT EXISTS state TEXT NOT NULL DEFAULT 'MA';
CREATE INDEX IF NOT EXISTS idx_facilities_state ON facilities(state);
CREATE INDEX IF NOT EXISTS idx_providers_state ON providers(state);
```

Create `supabase/migrations/002_provider_affiliations.sql`:
```sql
CREATE TABLE IF NOT EXISTS provider_affiliations (
    provider_npi      TEXT NOT NULL,
    facility_ccn      TEXT NOT NULL,
    affiliation_weight REAL DEFAULT 1.0 CHECK (affiliation_weight BETWEEN 0 AND 1),
    source            TEXT NOT NULL CHECK (source IN ('org_npi', 'address_match', 'zip_fallback', 'claims', 'self_reported')),
    confidence        REAL DEFAULT 0.5 CHECK (confidence BETWEEN 0 AND 1),
    created_at        TIMESTAMPTZ DEFAULT NOW(),
    updated_at        TIMESTAMPTZ DEFAULT NOW(),
    PRIMARY KEY (provider_npi, facility_ccn)
);

-- Backfill from existing facility_npi (column stores CCN despite the name)
INSERT INTO provider_affiliations (provider_npi, facility_ccn, affiliation_weight, source, confidence)
SELECT npi AS provider_npi, facility_npi AS facility_ccn, 1.0, 'address_match', 0.5
FROM providers
WHERE facility_npi IS NOT NULL
ON CONFLICT DO NOTHING;

ALTER TABLE provider_affiliations ENABLE ROW LEVEL SECURITY;
CREATE POLICY "Public read provider_affiliations" ON provider_affiliations FOR SELECT USING (true);
CREATE POLICY "Service write provider_affiliations" ON provider_affiliations FOR ALL USING (auth.role() = 'service_role');
CREATE INDEX IF NOT EXISTS idx_affiliations_provider ON provider_affiliations(provider_npi);
CREATE INDEX IF NOT EXISTS idx_affiliations_facility ON provider_affiliations(facility_ccn);
```

Create `supabase/migrations/003_state_adapters.sql`:
```sql
CREATE TABLE IF NOT EXISTS state_adapters (
    state_code        TEXT PRIMARY KEY,
    state_name        TEXT NOT NULL,
    adapter_status    TEXT NOT NULL DEFAULT 'planned' CHECK (adapter_status IN ('active', 'national_only', 'planned')),
    sources_available JSONB DEFAULT '[]',
    facility_count    INTEGER DEFAULT 0,
    provider_count    INTEGER DEFAULT 0,
    last_run_at       TIMESTAMPTZ
);

ALTER TABLE state_adapters ENABLE ROW LEVEL SECURITY;
CREATE POLICY "Public read state_adapters" ON state_adapters FOR SELECT USING (true);
CREATE POLICY "Service write state_adapters" ON state_adapters FOR ALL USING (auth.role() = 'service_role');

INSERT INTO state_adapters (state_code, state_name, adapter_status)
VALUES ('MA', 'Massachusetts', 'active')
ON CONFLICT DO NOTHING;
```

Create `supabase/migrations/004_drop_legacy_facility_npi.sql`:
```sql
-- Run ONLY after all providers have provider_affiliations rows
DROP INDEX IF EXISTS idx_providers_facility;
ALTER TABLE providers DROP COLUMN IF EXISTS facility_npi;
```

- [ ] **Step 2: Update supabase/schema.sql to reflect the final target schema**

Add the new tables and columns to `supabase/schema.sql` so it represents the complete schema after all migrations.

- [ ] **Step 3: Commit**

```bash
git add supabase/
git commit -m "feat: Supabase migration files for national expansion (state columns, affiliations, state_adapters)"
```

---

## Task 2: BaseStateAdapter and State Registry

**Files:**
- Create: `pipeline/states/__init__.py`
- Create: `pipeline/states/base.py`
- Create: `tests/test_state_base.py`

- [ ] **Step 1: Write failing tests**

```python
# tests/test_state_base.py
import pytest
from pipeline.states.base import BaseStateAdapter
from pipeline.models import MetricRecord


def test_base_state_adapter_is_abstract():
    with pytest.raises(TypeError):
        BaseStateAdapter()


def test_concrete_adapter_must_implement_all_methods():
    class IncompleteAdapter(BaseStateAdapter):
        state_code = "XX"
        state_name = "Test"
    with pytest.raises(TypeError):
        IncompleteAdapter()


def test_concrete_adapter_works():
    class TestAdapter(BaseStateAdapter):
        state_code = "XX"
        state_name = "Test State"

        def parse_birth_report(self):
            return [MetricRecord(
                entity_id="999", entity_type="facility", entity_name="Test Hospital",
                guideline_id="TEST-1", domain="labor_delivery", metric_value=25.0,
                metric_unit="percent", data_tier="T1", data_source="test",
                reporting_period="2024",
            )]

        def parse_medicaid_data(self):
            return []

        def get_state_config(self):
            return {"state_code": "XX", "state_fips": "99"}

        def get_facility_crosswalk(self):
            return {"STATE-999": "999"}

    adapter = TestAdapter()
    assert adapter.state_code == "XX"
    records = adapter.parse_birth_report()
    assert len(records) == 1
    assert records[0].entity_type == "facility"


def test_run_collects_all_sources():
    class TestAdapter(BaseStateAdapter):
        state_code = "XX"
        state_name = "Test State"

        def parse_birth_report(self):
            return [MetricRecord(
                entity_id="999", entity_type="facility", entity_name="Test",
                guideline_id="TEST-1", domain="labor_delivery", metric_value=25.0,
                metric_unit="percent", data_tier="T1", data_source="test",
                reporting_period="2024",
            )]

        def parse_medicaid_data(self):
            return [MetricRecord(
                entity_id="999", entity_type="facility", entity_name="Test",
                guideline_id="TEST-2", domain="postpartum", metric_value=80.0,
                metric_unit="percent", data_tier="T1", data_source="test",
                reporting_period="2024",
            )]

        def get_state_config(self):
            return {}

        def get_facility_crosswalk(self):
            return {}

    adapter = TestAdapter()
    records = adapter.run()
    assert len(records) == 2
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m pytest tests/test_state_base.py -v`
Expected: FAIL — ModuleNotFoundError

- [ ] **Step 3: Write implementation**

```python
# pipeline/states/__init__.py
import os
import importlib
import logging

logger = logging.getLogger(__name__)

_STATE_REGISTRY: dict = {}


def register_state(state_code: str, module_path: str):
    _STATE_REGISTRY[state_code.upper()] = module_path


def get_state_adapter(state_code: str):
    """Return an instance of the state adapter for the given state code."""
    state_code = state_code.upper()
    if state_code not in _STATE_REGISTRY:
        # Try auto-discovery
        states_dir = os.path.dirname(__file__)
        state_dir = os.path.join(states_dir, state_code.lower())
        if os.path.isdir(state_dir):
            module_path = f"pipeline.states.{state_code.lower()}"
            register_state(state_code, module_path)
        else:
            return None

    module_path = _STATE_REGISTRY[state_code]
    try:
        module = importlib.import_module(module_path)
        return module.get_adapter()
    except (ImportError, AttributeError) as e:
        logger.error(f"Failed to load state adapter for {state_code}: {e}")
        return None


def list_active_states() -> list[str]:
    """Return list of state codes that have adapter folders."""
    states_dir = os.path.dirname(__file__)
    states = []
    for entry in os.listdir(states_dir):
        entry_path = os.path.join(states_dir, entry)
        if os.path.isdir(entry_path) and not entry.startswith("_"):
            init_file = os.path.join(entry_path, "__init__.py")
            if os.path.exists(init_file):
                states.append(entry.upper())
    return sorted(states)
```

```python
# pipeline/states/base.py
import logging
from abc import ABC, abstractmethod
from pipeline.models import MetricRecord

logger = logging.getLogger(__name__)


class BaseStateAdapter(ABC):
    state_code: str = ""
    state_name: str = ""

    @abstractmethod
    def parse_birth_report(self) -> list[MetricRecord]:
        """Parse state vital statistics/birth report into facility-level metrics."""
        ...

    @abstractmethod
    def parse_medicaid_data(self) -> list[MetricRecord]:
        """Parse state Medicaid quality reports into HEDIS metrics."""
        ...

    @abstractmethod
    def get_state_config(self) -> dict:
        """Return state FIPS code, facility list, data source URLs."""
        ...

    @abstractmethod
    def get_facility_crosswalk(self) -> dict[str, str]:
        """Return mapping of state facility IDs to CMS CCNs."""
        ...

    def run(self) -> list[MetricRecord]:
        """Run all state-specific data collection. Returns combined MetricRecords."""
        records = []
        try:
            birth_records = self.parse_birth_report()
            logger.info(f"[{self.state_code}] Birth report: {len(birth_records)} records")
            records.extend(birth_records)
        except Exception as e:
            logger.error(f"[{self.state_code}] Birth report failed: {e}")

        try:
            medicaid_records = self.parse_medicaid_data()
            logger.info(f"[{self.state_code}] Medicaid data: {len(medicaid_records)} records")
            records.extend(medicaid_records)
        except Exception as e:
            logger.error(f"[{self.state_code}] Medicaid data failed: {e}")

        logger.info(f"[{self.state_code}] Total state records: {len(records)}")
        return records
```

- [ ] **Step 4: Run tests**

Run: `python -m pytest tests/test_state_base.py -v`
Expected: All 4 tests PASS

- [ ] **Step 5: Commit**

```bash
git add pipeline/states/ tests/test_state_base.py
git commit -m "feat: BaseStateAdapter ABC and state registry"
```

---

## Task 3: Massachusetts State Adapter

**Files:**
- Create: `pipeline/states/ma/__init__.py`
- Create: `pipeline/states/ma/config.yaml`
- Create: `pipeline/states/ma/birth_report.py`
- Create: `pipeline/states/ma/medicaid.py`
- Create: `tests/test_state_ma.py`

Refactor existing MA-specific code from `pipeline/adapters/real_data.py` into the state adapter structure.

- [ ] **Step 1: Write failing tests**

```python
# tests/test_state_ma.py
import pytest
from pipeline.states import get_state_adapter, list_active_states
from pipeline.states.ma.birth_report import MABirthReportParser
from pipeline.states.ma.medicaid import MAMedicaidParser


def test_ma_adapter_registered():
    adapter = get_state_adapter("MA")
    assert adapter is not None
    assert adapter.state_code == "MA"
    assert adapter.state_name == "Massachusetts"


def test_ma_in_active_states():
    states = list_active_states()
    assert "MA" in states


def test_ma_birth_report_parser():
    parser = MABirthReportParser()
    records = parser.parse()
    assert len(records) > 0
    # All records should be facility type
    assert all(r.entity_type == "facility" for r in records)
    # Should have cesarean-related records
    cesarean = [r for r in records if "cesarean" in r.guideline_id.lower() or "OCC-1" in r.guideline_id]
    assert len(cesarean) > 0


def test_ma_birth_report_has_real_hospitals():
    parser = MABirthReportParser()
    records = parser.parse()
    names = {r.entity_name for r in records}
    # Should contain known MA hospitals
    assert any("Brigham" in n for n in names)


def test_ma_state_config():
    adapter = get_state_adapter("MA")
    config = adapter.get_state_config()
    assert config["state_code"] == "MA"
    assert config["state_fips"] == "25"


def test_ma_adapter_run():
    adapter = get_state_adapter("MA")
    records = adapter.run()
    assert len(records) > 0
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m pytest tests/test_state_ma.py -v`
Expected: FAIL

- [ ] **Step 3: Create config.yaml**

```yaml
# pipeline/states/ma/config.yaml
state_code: MA
state_name: Massachusetts
state_fips: "25"
data_sources:
  birth_report:
    path: "data/sources/ma_dph_birth_report_2022.pdf"
    format: pdf
    year: 2022
    table_20_pages: [46, 47]
    table_13_pages: [30, 31]
  medicaid:
    path: "data/sources/masshealth_eqr_2024.pdf"
    format: pdf
    year: 2024
```

- [ ] **Step 4: Create birth_report.py**

Refactor `parse_dph_birth_report()` from `pipeline/adapters/real_data.py` into a class:

```python
# pipeline/states/ma/birth_report.py
import os
import logging
import pdfplumber
from pipeline.models import MetricRecord

logger = logging.getLogger(__name__)

DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "..", "data", "sources")


class MABirthReportParser:
    """Parses the Massachusetts DPH Annual Birth Report PDF."""

    def __init__(self, pdf_path: str = None):
        self.pdf_path = pdf_path or os.path.join(DATA_DIR, "ma_dph_birth_report_2022.pdf")

    def parse(self) -> list[MetricRecord]:
        """Parse Tables 13 and 20 from the MA DPH Birth Report."""
        records = []
        if not os.path.exists(self.pdf_path):
            logger.warning(f"MA birth report not found at {self.pdf_path}")
            return records
        records.extend(self._parse_table_20())
        records.extend(self._parse_table_13())
        return records

    def _parse_table_20(self) -> list[MetricRecord]:
        """Table 20: Cesarean Deliveries and VBACs by Facility."""
        # Copy the parsing logic from pipeline/adapters/real_data.py parse_dph_birth_report()
        # for Table 20 (pages 46-47). Return MetricRecords with guideline_ids:
        # - dph_total_cesarean_rate
        # - dph_primary_cesarean_rate
        # - dph_vbac_rate
        records = []
        try:
            with pdfplumber.open(self.pdf_path) as pdf:
                for page_num in [45, 46]:  # 0-indexed
                    if page_num >= len(pdf.pages):
                        continue
                    page = pdf.pages[page_num]
                    tables = page.extract_tables()
                    for table in tables:
                        for row in table:
                            if not row or not row[0]:
                                continue
                            record = self._parse_cesarean_row(row)
                            if record:
                                records.extend(record)
        except Exception as e:
            logger.error(f"Failed to parse Table 20: {e}")
        return records

    def _parse_cesarean_row(self, row) -> list[MetricRecord]:
        """Parse a single row from Table 20 into MetricRecords."""
        # Skip header and total rows
        facility_name = str(row[0]).strip()
        if not facility_name or facility_name.startswith("Table") or facility_name == "Facility1" or facility_name.startswith("State"):
            return []

        records = []
        try:
            # Row format: Facility, Deliveries N, Total Cesareans N, %, Primary N, %, Repeat N, %, VBACs N, %
            total_cesarean_pct = self._safe_float(row[3]) if len(row) > 3 else None
            primary_cesarean_pct = self._safe_float(row[5]) if len(row) > 5 else None
            vbac_pct = self._safe_float(row[9]) if len(row) > 9 else None
            deliveries = self._safe_int(row[1]) if len(row) > 1 else None

            if total_cesarean_pct is not None:
                records.append(MetricRecord(
                    entity_id=facility_name, entity_type="facility", entity_name=facility_name,
                    guideline_id="dph_total_cesarean_rate", domain="labor_delivery",
                    metric_value=total_cesarean_pct, metric_unit="percent", data_tier="T1",
                    data_source="dph_birth_report", reporting_period="2022",
                    benchmark_value=23.9, benchmark_source="ACOG OCC #1"))

            if primary_cesarean_pct is not None:
                records.append(MetricRecord(
                    entity_id=facility_name, entity_type="facility", entity_name=facility_name,
                    guideline_id="dph_primary_cesarean_rate", domain="labor_delivery",
                    metric_value=primary_cesarean_pct, metric_unit="percent", data_tier="T1",
                    data_source="dph_birth_report", reporting_period="2022",
                    benchmark_value=23.9, benchmark_source="ACOG OCC #1"))

            if vbac_pct is not None:
                records.append(MetricRecord(
                    entity_id=facility_name, entity_type="facility", entity_name=facility_name,
                    guideline_id="dph_vbac_rate", domain="labor_delivery",
                    metric_value=vbac_pct, metric_unit="percent", data_tier="T1",
                    data_source="dph_birth_report", reporting_period="2022",
                    benchmark_value=60.0, benchmark_source="ACOG PB #205"))
        except Exception as e:
            logger.warning(f"Failed to parse cesarean row for {facility_name}: {e}")
        return records

    def _parse_table_13(self) -> list[MetricRecord]:
        """Table 13: Birth Characteristics by Facility."""
        records = []
        try:
            with pdfplumber.open(self.pdf_path) as pdf:
                for page_num in [29, 30]:  # 0-indexed
                    if page_num >= len(pdf.pages):
                        continue
                    page = pdf.pages[page_num]
                    tables = page.extract_tables()
                    for table in tables:
                        for row in table:
                            if not row or not row[0]:
                                continue
                            record = self._parse_birth_char_row(row)
                            if record:
                                records.extend(record)
        except Exception as e:
            logger.error(f"Failed to parse Table 13: {e}")
        return records

    def _parse_birth_char_row(self, row) -> list[MetricRecord]:
        """Parse a row from Table 13."""
        facility_name = str(row[0]).strip()
        if not facility_name or facility_name.startswith("Table") or facility_name.startswith("Facility") or facility_name.startswith("State"):
            return []

        records = []
        try:
            low_bw_pct = self._safe_float(row[2]) if len(row) > 2 else None
            adequate_pnc_pct = self._safe_float(row[4]) if len(row) > 4 else None
            preterm_pct = self._safe_float(row[6]) if len(row) > 6 else None

            if low_bw_pct is not None:
                records.append(MetricRecord(
                    entity_id=facility_name, entity_type="facility", entity_name=facility_name,
                    guideline_id="dph_low_birthweight_rate", domain="prenatal",
                    metric_value=low_bw_pct, metric_unit="percent", data_tier="T1",
                    data_source="dph_birth_report", reporting_period="2022"))

            if adequate_pnc_pct is not None:
                records.append(MetricRecord(
                    entity_id=facility_name, entity_type="facility", entity_name=facility_name,
                    guideline_id="dph_adequate_prenatal_care_rate", domain="prenatal",
                    metric_value=adequate_pnc_pct, metric_unit="percent", data_tier="T1",
                    data_source="dph_birth_report", reporting_period="2022"))

            if preterm_pct is not None:
                records.append(MetricRecord(
                    entity_id=facility_name, entity_type="facility", entity_name=facility_name,
                    guideline_id="dph_preterm_rate", domain="prenatal",
                    metric_value=preterm_pct, metric_unit="percent", data_tier="T1",
                    data_source="dph_birth_report", reporting_period="2022"))
        except Exception as e:
            logger.warning(f"Failed to parse birth char row for {facility_name}: {e}")
        return records

    @staticmethod
    def _safe_float(val) -> float | None:
        if val is None:
            return None
        val = str(val).strip().replace(",", "")
        if not val or val.startswith("--") or val.startswith("***"):
            return None
        try:
            return float(val)
        except ValueError:
            return None

    @staticmethod
    def _safe_int(val) -> int | None:
        if val is None:
            return None
        val = str(val).strip().replace(",", "")
        if not val or val.startswith("--"):
            return None
        try:
            return int(float(val))
        except ValueError:
            return None
```

- [ ] **Step 5: Create medicaid.py**

```python
# pipeline/states/ma/medicaid.py
import os
import logging
import pdfplumber
from pipeline.models import MetricRecord

logger = logging.getLogger(__name__)

DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "..", "data", "sources")


class MAMedicaidParser:
    """Parses the MassHealth EQR Technical Report PDF for HEDIS measures."""

    def __init__(self, pdf_path: str = None):
        self.pdf_path = pdf_path or os.path.join(DATA_DIR, "masshealth_eqr_2024.pdf")

    def parse(self) -> list[MetricRecord]:
        if not os.path.exists(self.pdf_path):
            logger.warning(f"MassHealth EQR report not found at {self.pdf_path}")
            return []
        # Reuse logic from pipeline/adapters/real_data.py parse_masshealth_eqr()
        # Returns plan-level HEDIS measures (PPC timeliness, PPC postpartum)
        logger.info("Parsing MassHealth EQR report (limited measures available)")
        return []  # Most HEDIS rates not extractable from this PDF format
```

- [ ] **Step 6: Create __init__.py**

```python
# pipeline/states/ma/__init__.py
from pipeline.states.base import BaseStateAdapter
from pipeline.states.ma.birth_report import MABirthReportParser
from pipeline.states.ma.medicaid import MAMedicaidParser
from pipeline.models import MetricRecord
import os
import yaml


class MassachusettsAdapter(BaseStateAdapter):
    state_code = "MA"
    state_name = "Massachusetts"

    def __init__(self):
        config_path = os.path.join(os.path.dirname(__file__), "config.yaml")
        with open(config_path) as f:
            self._config = yaml.safe_load(f)

    def parse_birth_report(self) -> list[MetricRecord]:
        parser = MABirthReportParser()
        return parser.parse()

    def parse_medicaid_data(self) -> list[MetricRecord]:
        parser = MAMedicaidParser()
        return parser.parse()

    def get_state_config(self) -> dict:
        return self._config

    def get_facility_crosswalk(self) -> dict[str, str]:
        # MA facilities use their name as entity_id in DPH data
        # Crosswalk to CMS CCN would be done in entity resolution
        return {}


def get_adapter() -> MassachusettsAdapter:
    return MassachusettsAdapter()
```

- [ ] **Step 7: Install PyYAML if not present**

Run: `pip install pyyaml && pip freeze | grep -i yaml`

Add `pyyaml>=6.0` to `requirements.txt`.

- [ ] **Step 8: Run tests**

Run: `python -m pytest tests/test_state_ma.py -v`
Expected: All 6 tests PASS

- [ ] **Step 9: Commit**

```bash
git add pipeline/states/ma/ tests/test_state_ma.py requirements.txt
git commit -m "feat: Massachusetts state adapter with birth report and medicaid parsers"
```

---

## Task 4: Entity Resolution Module

**Files:**
- Create: `pipeline/entity_resolution.py`
- Create: `tests/test_entity_resolution.py`

- [ ] **Step 1: Write failing tests**

```python
# tests/test_entity_resolution.py
import pytest
from pipeline.entity_resolution import (
    resolve_affiliations,
    normalize_weights,
    match_by_address,
    match_by_zip,
)


def test_normalize_weights():
    affiliations = [
        {"provider_npi": "111", "facility_ccn": "A", "raw_weight": 3.0},
        {"provider_npi": "111", "facility_ccn": "B", "raw_weight": 1.0},
    ]
    result = normalize_weights(affiliations)
    assert abs(result[0]["affiliation_weight"] - 0.75) < 0.01
    assert abs(result[1]["affiliation_weight"] - 0.25) < 0.01


def test_normalize_weights_single():
    affiliations = [
        {"provider_npi": "111", "facility_ccn": "A", "raw_weight": 1.0},
    ]
    result = normalize_weights(affiliations)
    assert result[0]["affiliation_weight"] == 1.0


def test_match_by_zip():
    provider = {"npi": "111", "practice_zip": "02115"}
    facilities = [
        {"ccn": "220110", "zip": "02115", "name": "BWH"},
        {"ccn": "220086", "zip": "02215", "name": "BIDMC"},
        {"ccn": "220071", "zip": "02114", "name": "MGH"},
    ]
    matches = match_by_zip(provider, facilities)
    assert len(matches) == 1
    assert matches[0]["facility_ccn"] == "220110"


def test_resolve_affiliations_basic():
    providers = [
        {"npi": "111", "first_name": "Jane", "last_name": "Smith",
         "practice_zip": "02115", "practice_address": "75 Francis St, Boston, MA"},
    ]
    facilities = [
        {"ccn": "220110", "name": "BWH", "address": "75 Francis St", "city": "Boston",
         "state": "MA", "zip": "02115"},
    ]
    affiliations = resolve_affiliations(providers, facilities)
    assert len(affiliations) == 1
    assert affiliations[0]["provider_npi"] == "111"
    assert affiliations[0]["facility_ccn"] == "220110"
    assert affiliations[0]["affiliation_weight"] == 1.0


def test_resolve_multi_facility():
    providers = [
        {"npi": "111", "first_name": "Jane", "last_name": "Smith",
         "practice_zip": "02115", "practice_address": "75 Francis St, Boston, MA",
         "secondary_addresses": [{"zip": "02462", "address": "2014 Washington St, Newton, MA"}]},
    ]
    facilities = [
        {"ccn": "220110", "name": "BWH", "address": "75 Francis St", "city": "Boston",
         "state": "MA", "zip": "02115"},
        {"ccn": "220101", "name": "NWH", "address": "2014 Washington St", "city": "Newton",
         "state": "MA", "zip": "02462"},
    ]
    affiliations = resolve_affiliations(providers, facilities)
    assert len(affiliations) == 2
    # Weights should be normalized to 0.5 each
    weights = [a["affiliation_weight"] for a in affiliations]
    assert abs(sum(weights) - 1.0) < 0.01
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m pytest tests/test_entity_resolution.py -v`

- [ ] **Step 3: Write implementation**

```python
# pipeline/entity_resolution.py
"""Multi-facility provider-to-facility linking with weight normalization."""
import logging
from typing import Optional

logger = logging.getLogger(__name__)


def normalize_weights(affiliations: list[dict]) -> list[dict]:
    """Normalize raw_weight values so they sum to 1.0 per provider."""
    total = sum(a.get("raw_weight", 1.0) for a in affiliations)
    if total == 0:
        total = 1.0
    for a in affiliations:
        a["affiliation_weight"] = round(a.get("raw_weight", 1.0) / total, 4)
    return affiliations


def match_by_zip(provider: dict, facilities: list[dict]) -> list[dict]:
    """Match provider to facilities in the same ZIP code."""
    pzip = provider.get("practice_zip", "")[:5]
    if not pzip:
        return []
    matches = []
    for f in facilities:
        fzip = str(f.get("zip", ""))[:5]
        if fzip == pzip:
            matches.append({
                "provider_npi": provider["npi"],
                "facility_ccn": f["ccn"],
                "source": "zip_fallback",
                "confidence": 0.3,
                "raw_weight": 1.0,
            })
    return matches


def match_by_address(provider: dict, facilities: list[dict]) -> list[dict]:
    """Match provider to facilities by address prefix similarity."""
    paddr = provider.get("practice_address", "").lower().strip()
    if not paddr:
        return []

    matches = []
    for f in facilities:
        faddr = f.get("address", "").lower().strip()
        fcity = f.get("city", "").lower().strip()
        # Simple prefix match: first 10 chars of street address + same city
        if faddr and paddr[:10] == faddr[:10] and fcity and fcity in paddr:
            matches.append({
                "provider_npi": provider["npi"],
                "facility_ccn": f["ccn"],
                "source": "address_match",
                "confidence": 0.7,
                "raw_weight": 1.0,
            })
    return matches


def resolve_affiliations(
    providers: list[dict],
    facilities: list[dict],
) -> list[dict]:
    """
    Resolve provider-to-facility affiliations using address and ZIP matching.
    Returns normalized affiliation records ready for DB insertion.
    """
    all_affiliations = []

    for provider in providers:
        provider_affiliations = []

        # Try address match first (higher confidence)
        addr_matches = match_by_address(provider, facilities)
        provider_affiliations.extend(addr_matches)

        # Check secondary addresses if available
        for sec_addr in provider.get("secondary_addresses", []):
            sec_provider = {**provider, "practice_address": sec_addr.get("address", ""),
                           "practice_zip": sec_addr.get("zip", "")}
            sec_matches = match_by_address(sec_provider, facilities)
            for m in sec_matches:
                m["provider_npi"] = provider["npi"]
            provider_affiliations.extend(sec_matches)

        # If no address matches, fall back to ZIP
        if not provider_affiliations:
            zip_matches = match_by_zip(provider, facilities)
            provider_affiliations.extend(zip_matches)

        # Deduplicate by facility
        seen = set()
        unique = []
        for a in provider_affiliations:
            if a["facility_ccn"] not in seen:
                seen.add(a["facility_ccn"])
                unique.append(a)

        # Normalize weights
        if unique:
            unique = normalize_weights(unique)
            all_affiliations.extend(unique)

    logger.info(f"Resolved {len(all_affiliations)} affiliations for {len(providers)} providers")
    return all_affiliations
```

- [ ] **Step 4: Run tests**

Run: `python -m pytest tests/test_entity_resolution.py -v`
Expected: All 5 tests PASS

- [ ] **Step 5: Commit**

```bash
git add pipeline/entity_resolution.py tests/test_entity_resolution.py
git commit -m "feat: multi-facility entity resolution with address/ZIP matching and weight normalization"
```

---

## Task 5: Provider Scoring Module

**Files:**
- Create: `pipeline/provider_scoring.py`
- Create: `tests/test_provider_scoring.py`

- [ ] **Step 1: Write failing tests**

```python
# tests/test_provider_scoring.py
import pytest
from pipeline.provider_scoring import compute_provider_scores
from pipeline.models import DomainScore, EntityScore


def test_single_facility_provider():
    facility_scores = {
        "220110": EntityScore(
            entity_id="220110", entity_type="facility", entity_name="BWH",
            composite_score=83.0, coverage_pct=100.0, score_basis="direct",
            domain_scores={
                "labor_delivery": DomainScore("labor_delivery", 98.1, 20.0, 2, 2, 0, 0),
                "maternal_safety": DomainScore("maternal_safety", 90.8, 25.0, 2, 2, 0, 0),
                "prenatal": DomainScore("prenatal", 56.2, 30.0, 3, 0, 3, 0),
            },
        )
    }
    affiliations = [
        {"provider_npi": "111", "facility_ccn": "220110", "affiliation_weight": 1.0},
    ]
    provider_info = {"111": {"name": "Jane Smith, MD", "state": "MA"}}

    results = compute_provider_scores(affiliations, facility_scores, provider_info)
    assert "111" in results
    assert abs(results["111"].composite_score - 83.0) < 0.5
    assert "labor_delivery" in results["111"].domain_scores


def test_multi_facility_provider():
    facility_scores = {
        "220110": EntityScore(
            entity_id="220110", entity_type="facility", entity_name="BWH",
            composite_score=83.0, coverage_pct=100.0, score_basis="direct",
            domain_scores={
                "labor_delivery": DomainScore("labor_delivery", 80.0, 20.0, 2, 2, 0, 0),
                "maternal_safety": DomainScore("maternal_safety", 90.0, 25.0, 2, 2, 0, 0),
                "prenatal": DomainScore("prenatal", 60.0, 30.0, 3, 0, 3, 0),
            },
        ),
        "220101": EntityScore(
            entity_id="220101", entity_type="facility", entity_name="NWH",
            composite_score=76.0, coverage_pct=100.0, score_basis="direct",
            domain_scores={
                "labor_delivery": DomainScore("labor_delivery", 100.0, 20.0, 2, 2, 0, 0),
                "maternal_safety": DomainScore("maternal_safety", 80.0, 25.0, 2, 2, 0, 0),
                "prenatal": DomainScore("prenatal", 50.0, 30.0, 3, 0, 3, 0),
            },
        ),
    }
    affiliations = [
        {"provider_npi": "111", "facility_ccn": "220110", "affiliation_weight": 0.7},
        {"provider_npi": "111", "facility_ccn": "220101", "affiliation_weight": 0.3},
    ]
    provider_info = {"111": {"name": "Jane Smith, MD", "state": "MA"}}

    results = compute_provider_scores(affiliations, facility_scores, provider_info)
    p = results["111"]
    # labor_delivery: 80*0.7 + 100*0.3 = 86.0
    assert abs(p.domain_scores["labor_delivery"].score - 86.0) < 0.1
    # maternal_safety: 90*0.7 + 80*0.3 = 87.0
    assert abs(p.domain_scores["maternal_safety"].score - 87.0) < 0.1
    assert p.score_basis == "facility-derived"


def test_provider_with_no_facility_score():
    affiliations = [
        {"provider_npi": "999", "facility_ccn": "UNKNOWN", "affiliation_weight": 1.0},
    ]
    provider_info = {"999": {"name": "Unknown Doc", "state": "MA"}}

    results = compute_provider_scores(affiliations, {}, provider_info)
    assert "999" not in results  # No score if facility has no score
```

- [ ] **Step 2: Run tests, verify fail**

- [ ] **Step 3: Write implementation**

```python
# pipeline/provider_scoring.py
"""Compute provider scores from weighted facility affiliations at the domain level."""
import logging
from pipeline.models import DomainScore, EntityScore
from pipeline.scoring import compute_composite_score

logger = logging.getLogger(__name__)

DOMAIN_WEIGHTS = {
    "labor_delivery": 0.25, "prenatal": 0.20, "maternal_safety": 0.20,
    "postpartum": 0.15, "gynecologic": 0.10, "equity_mental_health": 0.10,
}


def compute_provider_scores(
    affiliations: list[dict],
    facility_scores: dict[str, EntityScore],
    provider_info: dict[str, dict],
) -> dict[str, EntityScore]:
    """
    Compute provider-level scores from weighted facility affiliations.
    Scoring happens at the domain level, then composite is computed from domains.
    """
    # Group affiliations by provider
    by_provider: dict[str, list[dict]] = {}
    for a in affiliations:
        by_provider.setdefault(a["provider_npi"], []).append(a)

    results = {}
    for provider_npi, provider_affs in by_provider.items():
        info = provider_info.get(provider_npi, {})
        name = info.get("name", provider_npi)
        state = info.get("state", "")

        # Collect all domains across affiliated facilities
        all_domains: set[str] = set()
        valid_affs = []
        for a in provider_affs:
            fs = facility_scores.get(a["facility_ccn"])
            if fs and fs.domain_scores:
                all_domains.update(fs.domain_scores.keys())
                valid_affs.append((a, fs))

        if not valid_affs:
            continue

        # Compute weighted domain scores
        domain_scores = {}
        for domain in all_domains:
            weighted_score = 0.0
            weighted_coverage = 0.0
            total_weight = 0.0
            total_guidelines = 0
            total_t1 = 0
            total_t2 = 0
            total_t3 = 0

            for aff, fs in valid_affs:
                ds = fs.domain_scores.get(domain)
                if ds is None:
                    continue
                w = aff["affiliation_weight"]
                weighted_score += ds.score * w
                weighted_coverage += ds.coverage_pct * w
                total_weight += w
                total_guidelines = max(total_guidelines, ds.guideline_count)
                total_t1 = max(total_t1, ds.t1_count)
                total_t2 = max(total_t2, ds.t2_count)
                total_t3 = max(total_t3, ds.t3_count)

            if total_weight > 0:
                domain_scores[domain] = DomainScore(
                    domain=domain,
                    score=round(weighted_score / total_weight, 1),
                    coverage_pct=round(weighted_coverage / total_weight, 1),
                    guideline_count=total_guidelines,
                    t1_count=total_t1,
                    t2_count=total_t2,
                    t3_count=total_t3,
                )

        # Compute composite from domain scores
        composite, coverage = compute_composite_score(domain_scores, DOMAIN_WEIGHTS)

        results[provider_npi] = EntityScore(
            entity_id=provider_npi,
            entity_type="provider",
            entity_name=name,
            composite_score=composite,
            domain_scores=domain_scores,
            coverage_pct=coverage,
            score_basis="facility-derived",
        )

    logger.info(f"Computed scores for {len(results)} providers")
    return results
```

- [ ] **Step 4: Run tests**

Run: `python -m pytest tests/test_provider_scoring.py -v`
Expected: All 3 tests PASS

- [ ] **Step 5: Commit**

```bash
git add pipeline/provider_scoring.py tests/test_provider_scoring.py
git commit -m "feat: domain-level weighted provider scoring from multi-facility affiliations"
```

---

## Task 6: CLI Updates

**Files:**
- Modify: `cli.py`
- Create: `tests/test_cli_states.py`

- [ ] **Step 1: Write failing tests**

```python
# tests/test_cli_states.py
import pytest
from click.testing import CliRunner
from cli import cli


def test_cli_has_state_flag():
    runner = CliRunner()
    result = runner.invoke(cli, ["run", "--help"])
    assert "--state" in result.output


def test_cli_has_add_state():
    runner = CliRunner()
    result = runner.invoke(cli, ["add-state", "--help"])
    assert result.exit_code == 0


def test_cli_has_state_status():
    runner = CliRunner()
    result = runner.invoke(cli, ["state-status"])
    assert result.exit_code == 0
    assert "MA" in result.output


def test_cli_run_defaults_to_ma(tmp_path):
    runner = CliRunner()
    db_path = str(tmp_path / "test.db")
    result = runner.invoke(cli, ["run", "--db-path", db_path, "--skip-push"])
    assert result.exit_code == 0
    assert "Pipeline complete" in result.output


def test_cli_add_state_scaffolds(tmp_path):
    runner = CliRunner()
    result = runner.invoke(cli, ["add-state", "TX", "--base-dir", str(tmp_path)])
    assert result.exit_code == 0
    assert "TX" in result.output
    # Check files were created
    import os
    assert os.path.exists(os.path.join(str(tmp_path), "tx", "__init__.py"))
    assert os.path.exists(os.path.join(str(tmp_path), "tx", "config.yaml"))
```

- [ ] **Step 2: Run tests, verify fail**

- [ ] **Step 3: Add --state flag to run command, add add-state and state-status commands**

Update `cli.py`:
- Add `--state` option to `run` command (default="MA")
- Add `add-state` command that scaffolds the state folder with template files
- Add `state-status` command that lists active states from `pipeline/states/`
- Keep all existing flags (`--skip-push`, `--real-data`, `--export-snapshots`, `--db-path`) working

Key changes to `run`:
- Add `@click.option("--state", default="MA", help="State code to run (or ALL)")`
- Add `@click.option("--national-only", is_flag=True, help="Only run national adapters")`
- After national adapters run, load the state adapter via `get_state_adapter(state)` and run it
- Pass state code to entity resolution and scoring

- [ ] **Step 4: Run all tests**

Run: `python -m pytest tests/ -v`
Expected: All tests pass (existing + new)

- [ ] **Step 5: Commit**

```bash
git add cli.py tests/test_cli_states.py
git commit -m "feat: CLI --state flag, add-state scaffolding, state-status command"
```

---

## Task 7: Update Push Module and Integration Test

**Files:**
- Modify: `pipeline/push.py`
- Modify: `pipeline/db.py`

- [ ] **Step 1: Update push.py**

Add `state` field to facility and provider formatting. Add `push_affiliations()` function. Add `push_state_status()` function.

```python
def format_facility_for_supabase(entity, state="MA"):
    return {"ccn": entity.entity_id, "npi": entity.entity_id, "name": entity.entity_name,
            "composite_score": entity.composite_score, "state": state,
            "domain_scores": {d: ds.to_dict() for d, ds in entity.domain_scores.items()},
            "coverage_pct": entity.coverage_pct, "score_basis": entity.score_basis}

def format_provider_for_supabase(entity, state="MA"):
    return {"npi": entity.entity_id, "name": entity.entity_name, "specialty": "OB/GYN",
            "composite_score": entity.composite_score, "state": state,
            "domain_scores": {d: ds.to_dict() for d, ds in entity.domain_scores.items()},
            "score_basis": entity.score_basis, "coverage_pct": entity.coverage_pct}

def push_affiliations(affiliations: list[dict]):
    # Upsert to provider_affiliations table
    ...

def push_state_status(state_code, state_name, status, facility_count, provider_count):
    # Upsert to state_adapters table
    ...
```

- [ ] **Step 2: Update db.py**

Add `provider_affiliations` and `state_adapters` tables to SQLite schema in `init_db()`.

- [ ] **Step 3: Run full pipeline end-to-end**

```bash
python cli.py run --state MA --skip-push
python cli.py state-status
python cli.py query "Brigham"
```

- [ ] **Step 4: Run all tests**

Run: `python -m pytest tests/ -v`
Expected: All tests pass

- [ ] **Step 5: Commit**

```bash
git add pipeline/push.py pipeline/db.py
git commit -m "feat: push affiliations and state status to Supabase, update SQLite schema"
```

---

## Task 8: Run Migrations and Full Integration Test

- [ ] **Step 1: Print migration SQL for user to run**

Display the contents of migrations 001-003 for the user to paste into Supabase SQL Editor.

- [ ] **Step 2: Run full pipeline with real data**

```bash
python cli.py run --state MA --real-data --export-snapshots
```

- [ ] **Step 3: Verify Supabase data**

```python
# Check facilities have state column
# Check provider_affiliations has data
# Check state_adapters has MA row
```

- [ ] **Step 4: Run all tests one final time**

```bash
python -m pytest tests/ -v
```

- [ ] **Step 5: Commit**

```bash
git add -A
git commit -m "feat: national expansion backend complete — state adapters, multi-facility scoring, entity resolution"
```
