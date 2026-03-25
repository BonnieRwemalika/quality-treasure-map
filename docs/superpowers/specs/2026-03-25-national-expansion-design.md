# ACOG Quality Scoring — National Expansion Design Spec

**Date:** 2026-03-25
**Scope:** Expand from Massachusetts-only to all 50 US states, state-by-state rollout
**Context:** Builds on the existing MA prototype (pipeline, Supabase, Vercel webapp). This spec covers the framework changes needed to support multiple states, multi-facility provider scoring, and national-scale entity resolution.

---

## 1. Rollout Strategy

- **State-by-state rollout**, starting with Massachusetts (already complete)
- Each state requires a **custom adapter** (birth report parser + state-specific data sources)
- **Every state gets a baseline score from day one** using national data sources (CMS, CDC, NPPES, Leapfrog)
- State-specific adapters improve accuracy when built
- Current tech stack (Python CLI + Supabase + Vercel) stays until it hits a scaling wall

---

## 2. State Adapter Framework

Each state is a self-contained module with a standard interface.

### Folder Structure

```
pipeline/states/
├── __init__.py
├── base.py              # BaseStateAdapter interface
├── ma/
│   ├── __init__.py
│   ├── config.yaml      # State-specific settings
│   ├── birth_report.py  # DPH PDF parser
│   ├── medicaid.py      # MassHealth EQR parser
│   └── sample_data/     # Test fixtures
├── tx/
│   ├── __init__.py
│   ├── config.yaml
│   ├── birth_report.py
│   └── medicaid.py
└── ca/
    └── ...
```

### BaseStateAdapter Interface

```python
class BaseStateAdapter(ABC):
    state_code: str       # 'MA', 'TX', 'CA'
    state_name: str       # 'Massachusetts', 'Texas', 'California'

    @abstractmethod
    def parse_birth_report(self) -> list[MetricRecord]:
        """Parse state vital statistics/birth report into facility-level metrics."""

    @abstractmethod
    def parse_medicaid_data(self) -> list[MetricRecord]:
        """Parse state Medicaid quality reports into HEDIS metrics."""

    @abstractmethod
    def get_state_config(self) -> dict:
        """Return state FIPS code, facility list, data source URLs."""

    @abstractmethod
    def get_facility_crosswalk(self) -> dict[str, str]:
        """Return mapping of state facility IDs to CMS CCNs."""
```

### config.yaml per state

```yaml
state_code: MA
state_name: Massachusetts
state_fips: "25"
data_sources:
  birth_report:
    url: "https://www.mass.gov/doc/2022-birth-report/download"
    format: pdf
    year: 2022
  medicaid:
    url: "https://www.mass.gov/doc/managed-care-organizations-mco-eqr-technical-report-2024-0/download"
    format: pdf
    year: 2024
  apcd:
    status: planned
    agency: CHIA
    url: "https://www.chiamass.gov/case-mix-application-documents/"
```

The scoring engine, national adapters, and Supabase push logic remain shared — they are state-agnostic.

---

## 3. Multi-Facility Provider Scoring

### Data Model

```
Current:  Provider → 1 Facility (single facility_npi)
New:      Provider → N Facilities (with affiliation weight)
```

### Provider-Facility Affiliations

```
provider_affiliations:
  provider_npi        TEXT NOT NULL
  facility_ccn        TEXT NOT NULL
  affiliation_weight  REAL DEFAULT 1.0    # 0.0–1.0, sums to 1.0 per provider
  source              TEXT NOT NULL        # 'org_npi', 'address_match', 'zip_fallback', 'claims', 'self_reported'
  confidence          REAL DEFAULT 0.5     # 0.0–1.0
  PRIMARY KEY (provider_npi, facility_ccn)
```

### Weight Determination (priority order)

1. **Organization NPI affiliation** — NPPES records include organization NPI. Match to facility. Weight = 1.0 if single affiliation, split evenly if multiple.
2. **Address matching** — geocode provider practice address + facility address, match within 0.5 mile radius. If multiple addresses, weight = 1/N (equal split).
3. **Claims data** (when available) — weight proportional to delivery volume at each facility. Overrides address-based weights.
4. **Self-reported** — provider confirms affiliations during marketplace onboarding. Overrides all automated methods.
5. **ZIP code fallback** — if no match, link to all L&D facilities in same ZIP with equal weight. Flagged as low confidence.

### Provider Composite Score

```
provider_score = sum(facility_score_i * affiliation_weight_i)
```

Example: Dr. Smith delivers 70% at BWH (score 66.6) and 30% at Newton-Wellesley (score 76.4):
```
provider_score = (66.6 × 0.7) + (76.4 × 0.3) = 69.5
```

### Provider-Specific Adjustments

On top of the weighted facility score, individual provider data can adjust the score:
- **Volume bonus** — providers with higher delivery volume get a small reliability boost (+1 to +3 points)
- **Self-attestation overlay** — provider attests to T3 guidelines (protocols, training) that add points in domains where their facility has no data
- Adjustments capped at +/- 10 points to prevent gaming
- All adjustments are transparent in the score breakdown

---

## 4. National Data Sources

### Tier A — National (all 50 states, available now)

| Source | Granularity | Metrics | Access |
|---|---|---|---|
| NPPES Bulk Download | Provider + facility | All US OB/GYNs, addresses, affiliations | Free, monthly update |
| CMS Hospital General Info | Facility | CCN, name, address, hospital type | Free CSV download |
| CMS Care Compare | Facility | Patient safety indicators (PSI scores) | Free API |
| CDC WONDER Natality | State/county | Preterm birth, low birthweight, prenatal care | Free API |
| Leapfrog (public) | Facility | NTSV C-section rate, episiotomy rate | Free (one-at-a-time) |

These cover 3 domains (labor & delivery, maternal safety, prenatal) — enough for composite scores nationally.

### Tier B — State-specific (custom adapter per state)

| Source | Availability | Metrics |
|---|---|---|
| State vital statistics / birth reports | All 50 states (format varies) | Facility-level C-section, VBAC, prenatal care |
| State all-payer claims databases (APCDs) | ~20 states | Provider-level procedure data |
| State Medicaid quality reports | All 50 states (format varies) | HEDIS measures for Medicaid population |
| State perinatal quality collaboratives | ~40 states (via AIM) | Hemorrhage/HTN bundle compliance |

### Tier C — Purchased/partnered (future)

| Source | Metrics |
|---|---|
| Leapfrog licensed data | Bulk facility metrics nationally |
| Commercial payer data | Provider-level claims |
| State APCD data requests | Provider-level discharge records |

### Rollout per state

1. Day 1: National sources (Tier A) → baseline score for every state
2. State adapter: Parse state birth report (Tier B) → improved facility scores
3. Optional: Add Medicaid reports, APCD, PQC data as available

---

## 5. Entity Resolution at National Scale

### Step 1: National Facility Registry

Download CMS Hospital General Info. Filter to hospitals with obstetric services (~3,000 facilities). Store with CCN, name, address, coordinates, state.

### Step 2: National Provider Registry

Download NPPES bulk file. Filter by OB/GYN taxonomy codes (207V00000X, 207VG0400X, 207VX0201X). Result: ~40,000 providers with NPI, name, practice addresses.

### Step 3: Link Providers to Facilities

Matching logic in priority order:
1. **Organization NPI affiliation** — match organization NPI from NPPES to facility NPI. Highest confidence.
2. **Address matching** — geocode provider and facility addresses, match within 0.5 mile radius.
3. **ZIP code fallback** — link to all L&D facilities in same ZIP with equal weight. Lower confidence.
4. **Unresolved** — flagged for manual review or self-reported affiliation.

### Multi-Facility Detection

NPPES Practice Location Reference File includes secondary locations. Each address is matched separately. Default weight = 1/N, upgraded to volume-based weight when claims data is available.

### State Partitioning

Entity resolution runs per state. Each state adapter's `get_facility_crosswalk()` returns only that state's facilities.

### Expected Resolution Rates

| Method | Estimated coverage |
|---|---|
| Organization NPI match | ~30% |
| Address match | ~50% |
| ZIP fallback | ~15% |
| Unresolved | ~5% |

---

## 6. Schema Changes

### Modified Tables

**facilities** — add state column:
```sql
ALTER TABLE facilities ADD COLUMN state TEXT NOT NULL DEFAULT 'MA';
```

**providers** — replace single facility_npi with state, composite score now from weighted affiliations:
```sql
ALTER TABLE providers DROP COLUMN IF EXISTS facility_npi;
ALTER TABLE providers ADD COLUMN state TEXT NOT NULL DEFAULT 'MA';
```

### New Tables

**provider_affiliations:**
```sql
CREATE TABLE provider_affiliations (
    provider_npi      TEXT NOT NULL,
    facility_ccn      TEXT NOT NULL,
    affiliation_weight REAL DEFAULT 1.0,
    source            TEXT NOT NULL,
    confidence        REAL DEFAULT 0.5,
    PRIMARY KEY (provider_npi, facility_ccn)
);
```

**state_adapters:**
```sql
CREATE TABLE state_adapters (
    state_code        TEXT PRIMARY KEY,
    state_name        TEXT NOT NULL,
    adapter_status    TEXT NOT NULL DEFAULT 'planned',
    sources_available JSONB DEFAULT '[]',
    facility_count    INTEGER DEFAULT 0,
    provider_count    INTEGER DEFAULT 0,
    last_run_at       TIMESTAMPTZ
);
```

### Unchanged Tables

- `guideline_scores` — already entity-agnostic
- `raw_data_sources` — already has entity_id and source_name
- `guidelines_catalog` — ACOG guidelines are national

---

## 7. CLI Changes

### Updated Commands

```bash
python cli.py run --state MA              # run pipeline for one state
python cli.py run --state ALL             # run all active states
python cli.py run --national-only         # only national adapters (Tier A)
python cli.py add-state TX                # scaffold new state adapter folder
python cli.py state-status                # show active states, counts
```

The `run` command becomes state-aware:
1. Run national adapters once (NPPES, CMS, CDC WONDER)
2. Loop through each active state adapter
3. Run entity resolution per state
4. Score all entities
5. Push to Supabase

### New Command: add-state

Scaffolds the state adapter folder with template files:
```bash
python cli.py add-state TX
# Creates:
#   pipeline/states/tx/__init__.py
#   pipeline/states/tx/config.yaml (template)
#   pipeline/states/tx/birth_report.py (template with BaseStateAdapter)
#   pipeline/states/tx/medicaid.py (template)
```

---

## 8. Webapp Changes

### State Selector

- Dropdown on home page and step pages
- Default to MA
- Shows only states with `adapter_status = 'active'` or `'national_only'`

### Provider View (new)

Step 3 currently shows only facilities. Add a provider tab/toggle showing:
- Provider name, NPI, credential
- Composite score (weighted from affiliated facilities)
- Affiliated facilities with individual weights and scores
- Score basis breakdown

### Coverage Dashboard (new)

Simple view showing:
- Which states are active vs. national-only vs. planned
- Provider and facility counts per state
- Data coverage percentage per state (how many ACOG guidelines have data)

---

## 9. Scoring — No Changes

- ACOG benchmarks are **universal** — same targets for all states
- Scoring formulas unchanged (threshold, percentile, binary)
- Tier multipliers unchanged (T1=1.0, T2=0.75, T3=0.5)
- Domain weights unchanged
- Minimum 3-domain threshold for composite scores unchanged

---

## 10. What This Does NOT Include

- Automated scheduling (cron jobs for data updates)
- User authentication or role-based access
- Provider self-service portal for attestation
- Commercial payer data integrations
- APCD data request submissions
- Practice-level scoring (removed from scope)
