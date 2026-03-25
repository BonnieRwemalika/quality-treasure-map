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

### Integration with National Adapters

The existing national adapters (`LeapfrogAdapter`, `CMSAdapter`, `CDCWonderAdapter`, `NPPESAdapter` in `pipeline/adapters/`) keep their current `BaseAdapter` interface (`collect()`, `transform_row()`, `run()`). They are **not** refactored into `BaseStateAdapter`.

The pipeline `run` command orchestrates both:
1. Run national adapters once (shared across all states)
2. For each active state, call `state_adapter.parse_birth_report()` and `state_adapter.parse_medicaid_data()`
3. Merge all MetricRecords into the same scoring pipeline

State adapters produce `MetricRecord` objects identical to what national adapters produce — the scoring engine doesn't distinguish between them.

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

### Provider Score Calculation

Scoring happens at the **domain level**, not just the composite. For each domain:

```
provider_domain_score[d] = sum(facility_domain_score[d][i] * affiliation_weight_i)
```

The provider composite score is then computed from the weighted domain scores using the standard domain weights — identical to facility composite scoring.

This preserves the full domain-level breakdown in the provider's score, so the webapp can show per-domain details.

**Example:** Dr. Smith delivers 70% at BWH and 30% at Newton-Wellesley:
```
Labor & Delivery:  (BWH: 98.1 × 0.7) + (NWH: 96.0 × 0.3) = 97.5
Maternal Safety:   (BWH: 90.8 × 0.7) + (NWH: 88.0 × 0.3) = 90.0
Prenatal:          (BWH: 56.2 × 0.7) + (NWH: 60.0 × 0.3) = 57.3
Composite:         weighted average of domain scores = ~80.2
```

### Weight Normalization

After all affiliation sources are resolved for a provider, weights are **normalized to sum to 1.0**:

```
normalized_weight_i = raw_weight_i / sum(all_raw_weights)
```

Re-normalization runs whenever affiliations change (e.g., claims data arrives and overrides address-based weights). The normalization step is part of entity resolution, not scoring.

### Provider-Specific Adjustments

On top of the weighted facility score, individual provider data can adjust the score:
- **Volume bonus** — providers with higher delivery volume get a small reliability boost. Formula: `bonus = min(3, floor(annual_deliveries / 100))`. A provider with 100+ deliveries gets +1, 200+ gets +2, 300+ gets +3 (capped).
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

Matching logic in priority order (matches the 5 `source` values in `provider_affiliations`):
1. **`org_npi`** — match organization NPI from NPPES to facility NPI. Confidence: 0.9.
2. **`address_match`** — geocode provider and facility addresses, match within 0.5 mile radius. Confidence: 0.7.
3. **`zip_fallback`** — link to all L&D facilities in same ZIP with equal weight. Confidence: 0.3.
4. **`claims`** (when available) — delivery volume from claims data. Overrides automated weights. Confidence: 0.95.
5. **`self_reported`** — provider confirms during onboarding. Overrides all other methods. Confidence: 1.0.
6. **Unresolved** — providers with no match get no facility score. Flagged for manual review.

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

### Migration Plan

Run these migrations in order. Existing MA data is preserved — `facility_npi` is kept as a legacy column until all providers have `provider_affiliations` rows, then dropped in a later migration.

**Migration 1 — Add state columns:**
```sql
ALTER TABLE facilities ADD COLUMN IF NOT EXISTS state TEXT NOT NULL DEFAULT 'MA';
ALTER TABLE providers ADD COLUMN IF NOT EXISTS state TEXT NOT NULL DEFAULT 'MA';
CREATE INDEX IF NOT EXISTS idx_facilities_state ON facilities(state);
CREATE INDEX IF NOT EXISTS idx_providers_state ON providers(state);
```

**Migration 2 — Create provider_affiliations (backfill from existing facility_npi):**
```sql
CREATE TABLE IF NOT EXISTS provider_affiliations (
    provider_npi      TEXT NOT NULL REFERENCES providers(npi),
    facility_ccn      TEXT NOT NULL REFERENCES facilities(ccn),
    affiliation_weight REAL DEFAULT 1.0,
    source            TEXT NOT NULL CHECK (source IN ('org_npi', 'address_match', 'zip_fallback', 'claims', 'self_reported')),
    confidence        REAL DEFAULT 0.5,
    created_at        TIMESTAMPTZ DEFAULT NOW(),
    updated_at        TIMESTAMPTZ DEFAULT NOW(),
    PRIMARY KEY (provider_npi, facility_ccn)
);

-- Backfill from existing facility_npi
INSERT INTO provider_affiliations (provider_npi, facility_ccn, affiliation_weight, source, confidence)
SELECT npi, facility_npi, 1.0, 'address_match', 0.5
FROM providers
WHERE facility_npi IS NOT NULL
ON CONFLICT DO NOTHING;

-- RLS
ALTER TABLE provider_affiliations ENABLE ROW LEVEL SECURITY;
CREATE POLICY "Public read provider_affiliations" ON provider_affiliations FOR SELECT USING (true);
CREATE POLICY "Service write provider_affiliations" ON provider_affiliations FOR ALL USING (auth.role() = 'service_role');

-- Indexes
CREATE INDEX IF NOT EXISTS idx_affiliations_provider ON provider_affiliations(provider_npi);
CREATE INDEX IF NOT EXISTS idx_affiliations_facility ON provider_affiliations(facility_ccn);
```

**Migration 3 — Create state_adapters:**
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

-- RLS
ALTER TABLE state_adapters ENABLE ROW LEVEL SECURITY;
CREATE POLICY "Public read state_adapters" ON state_adapters FOR SELECT USING (true);
CREATE POLICY "Service write state_adapters" ON state_adapters FOR ALL USING (auth.role() = 'service_role');

-- Seed MA as active
INSERT INTO state_adapters (state_code, state_name, adapter_status)
VALUES ('MA', 'Massachusetts', 'active')
ON CONFLICT DO NOTHING;
```

**Migration 4 — Drop legacy column (run after all providers have affiliations):**
```sql
ALTER TABLE providers DROP COLUMN IF EXISTS facility_npi;
```

**Note:** The push module (`pipeline/push.py`) must be updated to write to `provider_affiliations` instead of `providers.facility_npi`. During the transition, both the old column and new table may coexist. The webapp should query `provider_affiliations` for the provider view.

### Unchanged Tables

- `guideline_scores` — already entity-agnostic
- `raw_data_sources` — already has entity_id and source_name
- `guidelines_catalog` — ACOG guidelines are national
- `practices` — already dropped (removed from scope)

---

## 7. CLI Changes

### Updated Commands

```bash
python cli.py run                         # backward-compatible: defaults to --state MA
python cli.py run --state MA              # run pipeline for one state
python cli.py run --state ALL             # run all active states
python cli.py run --national-only         # only Tier A national adapters + entity resolution (no state adapters)
python cli.py add-state TX                # scaffold new state adapter folder + insert state_adapters row
python cli.py state-status                # show active states, counts, coverage
```

**Backward compatibility:** `--state` defaults to `MA` so existing scripts work unchanged. The `--real-data` and `--skip-push` flags continue to work as before.

**`--national-only` behavior:** Runs NPPES, CMS Hospital Info, CMS Care Compare, CDC WONDER, and Leapfrog. Still runs entity resolution (which requires NPPES + facility data). Skips state-specific birth report and Medicaid parsers. Useful for bootstrapping a new state before its custom adapter is built.

The `run` command flow:
1. Run national adapters once (NPPES, CMS, CDC WONDER, Leapfrog)
2. Run entity resolution for the target state(s)
3. For each target state with `adapter_status = 'active'`: run state adapter
4. Score all entities in the target state(s)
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

Data source: queries the `state_adapters` Supabase table directly (same pattern as Step 3 querying `facilities`).

---

## 9. Scoring — Mostly Unchanged

- ACOG benchmarks are **universal** — same targets for all states
- Tier multipliers unchanged (T1=1.0, T2=0.75, T3=0.5)
- Domain weights unchanged
- Minimum 3-domain threshold for composite scores unchanged

### Percentile scoring population

The existing system changed CMS-PC-07 from percentile to threshold scoring because percentile scoring requires a population dataset. For the national expansion:

- **All guidelines use threshold or binary scoring** for the prototype. No percentile-based guidelines remain in the active catalog (CMS-PC-07 was converted to threshold in commit `6e755bc`).
- If percentile scoring is reintroduced later, the population should be **all national facilities with data for that metric**, not per-state. This gives a larger, more stable percentile distribution.

### CDC WONDER multi-state handling

CDC WONDER provides state-level and county-level data. For multi-state scoring:
- State-level data is distributed to all L&D facilities in that state as T2 proxy (same as current MA behavior)
- County-level data (when available) is distributed only to facilities in that county, providing more granular T2 proxy metrics
- The CDC WONDER adapter accepts a `state` parameter and queries data for the target state

---

## 10. What This Does NOT Include

- Automated scheduling (cron jobs for data updates)
- User authentication or role-based access
- Provider self-service portal for attestation
- Commercial payer data integrations
- APCD data request submissions
- Practice-level scoring (removed from scope)
