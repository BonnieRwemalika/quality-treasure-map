# Five-Dimension Utilization Scoring — Design Spec

**Date:** 2026-03-31
**Scope:** Score 537 MA OB-GYN providers across 5 dimensions using CMS Medicare billing data
**Approach:** Extend the existing ACOG pipeline (Approach A) with a new adapter and 4 scoring modules
**Data confirmed:** CMS API live, 2,592 billing records fetched, 537 unique NPIs, 136 HCPCS codes

---

## 1. Data Source

### CMS Medicare Physician & Other Practitioners (by Provider and Service)

- **API endpoint:** `https://data.cms.gov/data-api/v1/dataset/92396110-2aed-4d63-a6a2-5d6207d46a29/data`
- **Filters:** `Rndrng_Prvdr_State_Abrvtn=MA`, `Rndrng_Prvdr_Type=Obstetrics & Gynecology`
- **Page size:** 5,000 (all MA OB-GYN records fit in one page — confirmed 2,592 total)
- **Data year:** 2023 (most recent available as of 2026-03-31)
- **License:** Public domain (usa.gov/government-works)
- **Update cadence:** Annual (new release typically April-May)

### Fields Used

| CMS Field | Our Use |
|---|---|
| `Rndrng_NPI` | Provider identifier |
| `Rndrng_Prvdr_Last_Org_Name` / `First_Name` | Provider name |
| `Rndrng_Prvdr_Ent_Cd` | Entity type filter (I = individual) |
| `Rndrng_Prvdr_State_Abrvtn` | State filter |
| `Rndrng_Prvdr_Type` | Specialty filter (Obstetrics & Gynecology) |
| `HCPCS_Cd` | Billing code — core input for all 4 utilization dimensions |
| `HCPCS_Desc` | Code description (for display/debugging) |
| `Tot_Srvcs` | Service count — volume metric |
| `Tot_Benes` | Beneficiary count — patient volume |
| `Avg_Sbmtd_Chrg` | Submitted charge — Billing Quality input |
| `Avg_Mdcr_Alowd_Amt` | Medicare allowed amount — Billing Quality input |
| `Avg_Mdcr_Pymt_Amt` | Medicare payment — reference only |

### Cache Strategy

- First run: fetch from CMS API, save to `data/sources/cms_ma_obgyn_billing.json`
- Subsequent runs: read from cache file
- `--refresh-cms` CLI flag forces re-fetch
- JSON file includes `_metadata.fetched_at` timestamp for staleness detection

---

## 2. New Adapter

### `pipeline/adapters/cms_physician.py` — CMSPhysicianAdapter

```python
class CMSPhysicianAdapter:
    name = "cms_physician"
    DATASET_UUID = "92396110-2aed-4d63-a6a2-5d6207d46a29"
    API_BASE = "https://data.cms.gov/data-api/v1/dataset"
    CACHE_PATH = "data/sources/cms_ma_obgyn_billing.json"

    def fetch(self, state="MA", specialty="Obstetrics & Gynecology",
              force_refresh=False) -> list[dict]:
        """Fetch or load cached CMS billing data. Returns list of raw CMS rows."""

    def get_provider_billing(self, data) -> dict[str, list[dict]]:
        """Group raw rows by NPI. Returns {npi: [row, row, ...]}."""

    def get_peer_cohort(self, data, min_services=100) -> dict[str, list[dict]]:
        """Filter to providers with ≥min_services total. Returns {npi: [rows]}."""
```

Follows the existing adapter pattern (`.collect()`, `.run()`) but also exposes `.fetch()` for direct use by the scoring modules.

---

## 3. Database Schema Addition

### New table: `utilization_scores`

```sql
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

**`detail_json` structure:**

```json
{
  "peer_comparison": {
    "score": 85.2,
    "code_coverage": 73.3,
    "category_coverage": 83.3,
    "volume_concordance": 92.0,
    "codes_matched": 22,
    "reference_set_size": 30,
    "categories_covered": 5,
    "peer_cohort_size": 420
  },
  "volume_adequacy": {
    "score": 71.4,
    "detected_count": 7,
    "ok_count": 5,
    "flag_count": 2,
    "categories": [
      {"name": "Colposcopy", "state": "flag", "volume": 3, "floor": 15},
      {"name": "Office Visits (E/M)", "state": "ok", "volume": 446, "floor": 50}
    ]
  },
  "payer_diversity": {
    "score": 50.0,
    "is_single_payer": true,
    "single_payer_type": "medicare",
    "category_overlap": 0.0,
    "peer_p90": 0.70
  },
  "billing_quality": {
    "score": 87.3,
    "charge_score": 100,
    "ratio_score": 78.3,
    "charge_ratio": 1.82,
    "charge_band": "normal",
    "green_count": 8,
    "red_count": 2,
    "neutral_count": 20,
    "triggered_red_flags": ["R1"],
    "em_distribution": {"99213": 0.55, "99214": 0.33, "99215": 0.08}
  }
}
```

---

## 4. Scoring Modules

### 4.1 `pipeline/peer_comparison.py`

**Input:** `{npi: [billing_rows]}` for all peer cohort providers
**Output:** `{npi: PeerComparisonResult}`

**Reference code set** — built dynamically from the top 25-30 HCPCS codes billed by ≥5% of the peer cohort. From confirmed data, the top codes are:

| Rank | HCPCS | Providers (of 537) | Category |
|---|---|---|---|
| 1 | 99213 | 446 (83%) | Office Visits |
| 2 | G0101 | 352 (66%) | Screening |
| 3 | 99214 | 265 (49%) | Office Visits |
| 4 | Q0091 | 222 (41%) | Screening |
| 5 | 99203 | 113 (21%) | Office Visits |
| 6 | 99212 | 104 (19%) | Office Visits |
| 7 | 99204 | 91 (17%) | Office Visits |
| 8 | 76830 | 87 (16%) | Ultrasound |
| 9 | 99215 | 62 (12%) | Office Visits |
| 10 | 76856 | 47 (9%) | Ultrasound |

**6 workflow categories:**

| Category | Code Prefixes/Codes |
|---|---|
| Office Visits | 99203-99205, 99212-99215 |
| Obstetric Care | 59400, 59410, 59425, 59426, 59430, 59510, 59610 |
| Antepartum Surveillance | 59025, 76818 |
| Ultrasound | 76801, 76805, 76811, 76815, 76816, 76817, 76830, 76856, 76857 |
| GYN Procedures | 57452, 57454, 57288, 58100, 58300, 58301, 58558, 58661, 11982, 11983 |
| Screening & POC | G0101, Q0091, 88175, 81002, 81003, 81025, 36415 |

**Three metrics:**

```
code_coverage = |provider_codes ∩ reference_set| / |reference_set| * 100   (weight: 40%)
category_coverage = categories_with_billing / 6 * 100                      (weight: 30%)
volume_concordance = max(0, 100 - mean_abs_deviation_from_peer_medians * 100) (weight: 30%)

peer_comparison_score = code_coverage * 0.40 + category_coverage * 0.30 + volume_concordance * 0.30
```

### 4.2 `pipeline/volume_adequacy.py`

**Input:** `{npi: [billing_rows]}`, peer cohort medians per category
**Output:** `{npi: VolumeAdequacyResult}`

**10 categories** (excludes E/M — too high-volume to be informative):

| # | Category | HCPCS Codes |
|---|---|---|
| 1 | Obstetric Deliveries | 59400, 59410, 59510, 59610 |
| 2 | Antepartum Surveillance | 59025, 76818, 59426 |
| 3 | OB Ultrasound | 76801, 76805, 76811, 76815, 76816 |
| 4 | Transvaginal Ultrasound | 76817, 76830 |
| 5 | Colposcopy | 57452, 57454, 57455, 57460 |
| 6 | Endometrial Biopsy | 58100 |
| 7 | Hysteroscopy | 58558, 58559, 58560, 58563 |
| 8 | Laparoscopic GYN Surgery | 58661, 58662, 58670, 58671 |
| 9 | Contraceptive Procedures | 58300, 58301, 11982, 11983 |
| 10 | Cervical/Vaginal Screening | G0101, Q0091, 88175 |

**Scoring:**

```
FOR each category:
    floor = peer_median_services / 3
    IF provider_services == 0: state = "not_detected"
    ELIF provider_services >= floor: state = "ok"
    ELSE: state = "flag"

IF detected_count == 0: score = 50  (neutral)
ELSE: score = ok_count / detected_count * 100
```

### 4.3 `pipeline/payer_diversity.py`

**Input:** `{npi: [billing_rows]}` (Medicare), set of Medicaid NPIs from `nppes_ma_obgyn.json`
**Output:** `{npi: PayerDiversityResult}`

**Medicaid participation source:** The NPPES file (`nppes_ma_obgyn.json`) contains 692 MA OB-GYN providers. The CMS Medicare billing file contains 537. The ~155 providers in NPPES but absent from Medicare billing are likely Medicaid-dominant (actively practicing OB-GYN in MA per NPPES but no Medicare claims). We use this as a proxy: if a provider's NPI appears in BOTH the NPPES registry AND CMS Medicare billing, they have at least some dual-payer activity. The NPPES file has no explicit Medicaid field — taxonomy_code, name, address, and credentials only.

**Scoring:**

```
IF provider in CMS Medicare AND in NPPES (dual presence = proxy for dual-payer):
    category_overlap = medicare_categories_count / 6   (proxy — scope breadth as diversity signal)
    score = min(category_overlap / peer_p90, 1.0) * 100
ELIF provider in CMS Medicare only (not in NPPES OB-GYN list):
    score = 50 (neutral — cannot confirm specialty)
ELIF provider in NPPES only (no Medicare billing):
    score = 50 (neutral — single-payer Medicaid assumed)
    flag single_payer_type = "medicaid"
```

**Known limitation:** Without Medicaid code-level data, payer diversity is the weakest of the 4 utilization dimensions. The scoring is a proxy based on registry presence, not actual cross-payer billing comparison. Documented honestly.

### 4.4 `pipeline/billing_quality.py`

**Input:** `{npi: [billing_rows]}`, peer cohort charge distributions
**Output:** `{npi: BillingQualityResult}`

**Charge score (35%):**

```
charge_ratio = sum(row.Avg_Sbmtd_Chrg * row.Tot_Srvcs) / sum(row.Avg_Mdcr_Alowd_Amt * row.Tot_Srvcs)

IF p25 <= charge_ratio <= p75: charge_score = 100
ELIF p10 <= charge_ratio <= p90: charge_score = 70
ELSE: charge_score = 40
```

**Ratio score (65%):**

Green flags (indicators of quality practice):

| ID | Check | Numerator | Denominator | Expected Range |
|---|---|---|---|---|
| G1 | Screening-to-visit | G0101+Q0091 services | 99213+99214+99215 services | 0.08-0.50 |
| G2 | E/M complexity balance | 99214 services | 99213+99214 services | 0.30-0.70 |
| G3 | New patient breadth | distinct new E/M codes | 3 (99203/04/05) | ≥2 |
| G4 | Ultrasound-to-visit | 76830+76856 services | total E/M services | 0.02-0.30 |
| G5 | Procedure diversity | distinct procedure codes | total distinct codes | 0.15-0.60 |

Red flags (indicators of billing anomalies):

| ID | Check | Condition | Threshold |
|---|---|---|---|
| R1 | E/M upcoding | 99215 / (99213+99214+99215) | > 0.40 |
| R2 | New patient upcoding | 99205 / (99203+99204+99205) | > 0.50 |
| R3 | Single-code dominance | max_code_services / total_services | > 0.60 |
| R4 | Charge outlier concentration | codes where charge > p95 | > 30% of codes |
| R5 | Ultrasound overuse | US services / total services | > 0.40 |

Consistency checks:

| ID | Check | Expected Pattern |
|---|---|---|
| C1 | Screening pathway | G0101 present → Q0091 should be present |
| C2 | Visit complexity spectrum | If 99215 billed, 99213 should also be billed |
| C3 | Procedure-visit balance | If procedures billed, E/M should also be billed |

```
ratio_score = (green * 1.0 + neutral * 0.5 + red * 0.0) / total_checks * 100
billing_quality_score = charge_score * 0.35 + ratio_score * 0.65
```

**Note on ratio/flag counts:** The Sub-Treasure Maps define the full aspirational set (10 green, 12 red, 8 consistency). The implementation uses a reduced set based on what's actually computable from the Medicare data we have. Many obstetric ratios (G3 postpartum-to-delivery, R5 global OB inflation, R6 NST overuse) require obstetric billing codes that are scarce in Medicare data (OB patients are predominantly younger/Medicaid). The implementation documents which checks are active vs. deferred.

---

## 5. Shared Utilities

### `pipeline/utilization_common.py`

```python
def build_peer_cohort(billing_data: list[dict], min_services: int = 100) -> dict[str, list[dict]]:
    """Filter to individual providers with ≥min_services. Returns {npi: [rows]}."""

def get_provider_total_services(rows: list[dict]) -> int:
    """Sum Tot_Srvcs across all HCPCS codes for a provider."""

def classify_hcpcs(code: str) -> str:
    """Map HCPCS code to one of 6 workflow categories. Returns category name."""

def detect_subspecialist(npi: str, nppes_data: list[dict]) -> tuple[bool, str]:
    """Check NPPES taxonomy for OB-GYN subspecialty codes. Returns (is_sub, subspecialty_name)."""

def compute_percentile(value: float, distribution: list[float]) -> float:
    """Return percentile rank (0.0-1.0) of value within distribution."""
```

---

## 6. CLI Integration

### Modified `cli.py run` command

Add after existing Step 4b:

```python
# --- Step 5: Utilization scoring ---
if not skip_utilization:
    from pipeline.adapters.cms_physician import CMSPhysicianAdapter
    from pipeline.utilization_scoring import score_all_utilization

    click.echo("Step 5: Computing utilization scores...")
    cms_adapter = CMSPhysicianAdapter()
    billing_data = cms_adapter.fetch(state=state, force_refresh=refresh_cms)

    scored = score_all_utilization(conn, billing_data, providers, state=state)
    click.echo(f"  {scored} providers scored across 4 utilization dimensions")
```

### New CLI flags

| Flag | Default | Description |
|---|---|---|
| `--skip-utilization` | False | Skip Dimensions 2-5 scoring |
| `--refresh-cms` | False | Force re-fetch of CMS billing data from API |

### Updated `query` output

Shows all 5 dimensions when `utilization_scores` table has data for the queried provider.

---

## 7. Overall Composite Weights

| Dimension | Weight | Rationale |
|---|---|---|
| ACOG Concordance | 30% | Clinical quality against evidence-based standards — the highest-value signal |
| Peer Comparison | 20% | Practice scope and billing breadth — strong differentiator |
| Billing Quality | 20% | Billing integrity — catches anomalies the other scores miss |
| Volume Adequacy | 15% | Credibility of claimed services — narrower signal |
| Payer Diversity | 15% | Equitable access — weakest data, honest about proxy nature |

**When ACOG composite is null:** Its 30% weight redistributes proportionally (Peer: 28.6%, Billing: 28.6%, Volume: 21.4%, Payer: 21.4%).

**When payer diversity is single-payer:** Its weight is halved (7.5%), remainder redistributed.

---

## 8. Error Handling

| Scenario | Behavior |
|---|---|
| CMS API timeout/failure | Log warning, skip utilization scoring, ACOG scores unaffected |
| Provider has <100 Medicare services | Excluded from all 4 utilization scores (null) |
| Provider not in CMS billing data | Utilization scores = null, ACOG score stands alone |
| HCPCS code not in any category | Ignored for category-based metrics, still counted for total services |
| Peer cohort < 30 providers | Use national cohort (requires additional API call with state filter removed) |
| Division by zero in ratios | Check classified as "neutral" (0.5 credit) |

---

## 9. Files to Create/Modify

### New files (7):

| File | Purpose |
|---|---|
| `pipeline/adapters/cms_physician.py` | CMS API adapter with caching |
| `pipeline/peer_comparison.py` | Dimension 2 scoring |
| `pipeline/volume_adequacy.py` | Dimension 3 scoring |
| `pipeline/payer_diversity.py` | Dimension 4 scoring |
| `pipeline/billing_quality.py` | Dimension 5 scoring |
| `pipeline/utilization_common.py` | Shared utilities (cohort builder, HCPCS mapper, percentiles) |
| `pipeline/utilization_scoring.py` | Orchestrator: calls all 4 scorers, computes composites, writes DB |

### Modified files (2):

| File | Changes |
|---|---|
| `pipeline/db.py` | Add `utilization_scores` table to `init_db()`, add insert/query functions |
| `cli.py` | Add Step 5 to `run`, add `--skip-utilization` and `--refresh-cms` flags, update `query` and `export` |

### No changes to:

| File | Why |
|---|---|
| `pipeline/scoring.py` | ACOG scoring logic unchanged |
| `pipeline/models.py` | Utilization uses its own result types |
| `pipeline/transform.py` | Transform stage unchanged |
| Existing adapters | No modifications needed |
| Tests | New tests added, existing tests unchanged |

---

## 10. Testing Strategy

### Unit tests (new file: `tests/test_utilization_scoring.py`):

- Peer comparison: known billing data → expected score
- Volume adequacy: trace billing detection, neutral fallback
- Payer diversity: single-payer handling, dual-payer scoring
- Billing quality: charge bands, ratio flags, consistency checks
- HCPCS category mapper: all reference codes → correct categories
- Composite: weight redistribution when dimensions are null

### Integration test:

- Full pipeline run with cached CMS data: `python cli.py run --skip-push --real-data`
- Verify 537 providers scored, query a known provider, check all 5 dimensions populated

---

## 11. Known Limitations

| Limitation | Impact | Mitigation |
|---|---|---|
| Medicare data only (no Medicaid code-level) | Obstetric codes underrepresented (OB patients are younger, often Medicaid) | Document as known gap; obstetric-specific checks may have limited sensitivity |
| Avg 4.8 codes per provider | Many providers have sparse billing profiles; some checks will be "neutral" | Neutral checks get 0.5 credit, not penalty |
| CMS suppresses <11 beneficiaries | Some codes invisible even when billed | Treat suppressed codes as not_detected |
| Payer diversity is proxy-quality | No Medicaid code-level data available | Lowest weight (15%), honest about proxy nature |
| Subspecialist detection requires NPPES cross-ref | Extra lookup step | utilization_common.detect_subspecialist() handles this |
