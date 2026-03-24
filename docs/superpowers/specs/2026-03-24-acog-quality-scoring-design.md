# ACOG Quality Scoring System — Design Spec

**Date:** 2026-03-24
**Scope:** OB/GYN providers in Massachusetts
**Deadline:** Working prototype by 2026-03-27
**Context:** One of 5 quality scoring metrics (ACOG standards, peer comparison, volume/adequacy, billing quality, peer diversity) in a marketplace connecting medical providers and employers. This spec covers ACOG standards only.

---

## 1. ACOG Guidelines Catalog Structure

The system organizes ACOG guidelines into 6 clinical domains, each containing specific measurable guidelines:

| Domain | Example Guidelines | Est. Count |
|---|---|---|
| **Labor & Delivery** | NTSV C-section rate, VBAC rate, episiotomy rate, 3rd/4th degree laceration rate | ~10 |
| **Prenatal Care** | GDM screening, preeclampsia prophylaxis, aneuploidy screening, prenatal visit timeliness | ~10 |
| **Maternal Safety** | Hemorrhage protocol use, VTE risk assessment, severe HTN time-to-treatment, severe maternal morbidity rate | ~8 |
| **Postpartum Care** | Postpartum visit completion, depression screening, contraceptive counseling, breastfeeding support | ~6 |
| **Gynecologic Care** | Cervical cancer screening, minimally invasive hysterectomy rate, surgical antibiotic prophylaxis | ~6 |
| **Equity & Mental Health** | Outcome stratification by race/ethnicity, opioid screening, perinatal depression screening | ~5 |

Each guideline entry contains:

- **ACOG source document** — Practice Bulletin #, Committee Opinion #, Obstetric Care Consensus #
- **Measurable metric** — what to measure (rate, count, binary)
- **Data tier** — T1 (hard data), T2 (proxy), T3 (self-attestation)
- **Data source** — Leapfrog, CHIA, HEDIS, CMS, birth certificate, self-reported
- **Benchmark** — ACOG target or national/state percentile
- **Applies to** — Individual provider, practice, facility, or combination

### Key ACOG Documents by Domain

**Labor & Delivery:**
- Obstetric Care Consensus #1 — Safe Prevention of the Primary Cesarean Delivery (NTSV C-section rate)
- Practice Bulletin #205 — VBAC (attempt rate, success rate)
- Practice Bulletin #198 — Obstetric Lacerations (3rd/4th degree laceration rate)
- Committee Opinion #766 — Limiting Intervention During Labor (intervention rates)
- Practice Bulletin #216 — Macrosomia (estimated fetal weight documentation)

**Prenatal Care:**
- Practice Bulletin #190 — Gestational Diabetes (screening rate, timing)
- Practice Bulletin #222 — Gestational Hypertension/Preeclampsia (aspirin prophylaxis)
- Practice Bulletin #226 — Fetal Chromosomal Abnormality Screening (offering rate)
- Practice Bulletin #171 — Preterm Labor (antenatal corticosteroid rate)
- Practice Bulletin #201 — Pregestational Diabetes (HbA1c monitoring)

**Maternal Safety:**
- Practice Bulletin #183 — Postpartum Hemorrhage (protocol/bundle use, quantitative blood loss)
- Committee Opinion #794 — Quantitative Blood Loss (QBL measurement rate)
- Practice Bulletin #196 — Thromboembolism (VTE risk assessment rate)
- AIM Safety Bundles — Hemorrhage and Severe Hypertension (time to treatment)
- CMS eCQM PC-07 — Severe Obstetric Complications

**Postpartum Care:**
- Committee Opinion #736 — Optimizing Postpartum Care (visit timing/completion)
- Committee Opinion #757 — Perinatal Depression Screening (Edinburgh scale rate)
- Committee Opinion #670 — Postpartum Contraceptive Care (provision within 3/60 days)
- Joint Commission PC-05 — Exclusive Breast Milk Feeding

**Gynecologic Care:**
- Practice Bulletin #168 — Cervical Cancer Screening (Pap/HPV rates by age)
- Committee Opinion #701 — Route of Hysterectomy (minimally invasive rate)
- Practice Bulletin #195 — Prevention of Infection After Gyn Procedures (antibiotic prophylaxis)
- Practice Bulletin #174 — Adnexal Masses (imaging/referral patterns)

**Equity & Mental Health:**
- Committee Opinion #649 — Racial/Ethnic Disparities (stratified outcome reporting)
- Committee Opinion #711 — Opioid Use Disorder in Pregnancy (SBIRT screening, MAT referral)
- Committee Opinion #757 — Perinatal Depression (screening rate)

---

## 2. Data Tier System & Sources

### Tier Definitions

| Tier | Label | Description | Score Weight Multiplier |
|---|---|---|---|
| **T1** | Hard Data | Directly measured from public/purchased datasets. Objective, auditable. | 1.0x |
| **T2** | Proxy | Indirect indicator that reasonably approximates compliance. Documented rationale. | 0.75x |
| **T3** | Self-Attestation | Provider-submitted documentation or claims. Subject to verification. | 0.5x |

The weight multiplier means a T3 sub-score contributes less to the composite than a T1 sub-score.

### Data Sources (Massachusetts)

| Source | Type | Coverage | Key Metrics |
|---|---|---|---|
| **Leapfrog Group** | Public, free | Hospital-level | NTSV C-section rate, episiotomy rate |
| **CMS Care Compare** | Public, free | Hospital-level | Severe maternal morbidity, patient experience |
| **Joint Commission** | Public, free | Hospital-level | PC-02 (C-section), PC-05 (breastfeeding), PC-06 (newborn complications) |
| **CHIA Case Mix** | Public/request | Hospital-level, derivable to provider | Discharge data with ICD-10/DRG for obstetric admissions |
| **MA Birth Certificates (DPH)** | Public/request | Provider & facility | C-section, VBAC, prenatal care timing, maternal morbidity |
| **HEDIS (MassHealth MCOs)** | Published reports | Plan-level, ~40% of births | Prenatal/postpartum care, depression screening, cervical screening |
| **MPQC** | Collaborative | Participating hospitals | AIM bundle compliance (hemorrhage, HTN) |
| **CDC WONDER** | Public, free | State/county-level | Preterm birth, birth weight, prenatal care |
| **NPPES NPI Registry** | Public, free | Individual/organization | Provider-to-facility linking, specialty confirmation |
| **Provider self-report** | Submitted | Individual/practice | Unmeasurable guidelines |

### Entity-Level Data Availability

- **Facility-level:** Richest — Leapfrog, Joint Commission, CHIA, CMS all report here
- **Practice-level:** Derived by aggregating facility data + CHIA provider identifiers
- **Individual provider-level:** Hardest — primarily CHIA case mix, birth certificates, self-attestation

---

## 3. Scoring Methodology

### Per-Guideline Scoring

Each guideline metric produces a raw score from 0-100:

| Method | When Used | Example |
|---|---|---|
| **Threshold-based** | ACOG defines a clear target | NTSV C-section rate <= 23.9% = 100, linear decay above |
| **Percentile-based** | No clear target; compare to peers | Severe morbidity rate — score = percentile rank among MA providers |
| **Binary** | Compliance is yes/no | Has hemorrhage protocol? Yes = 100, No = 0 |

### Tier-Adjusted Score

```
adjusted_score = raw_score * tier_multiplier
```

A T3 perfect score of 100 contributes 50 effective points. A T1 perfect score contributes 100.

### Domain Roll-Up

Weighted average of tier-adjusted guideline scores within each domain:

```
domain_score = sum(adjusted_score_i * clinical_weight_i) / sum(clinical_weight_i)
```

Clinical weights reflect impact within the domain (e.g., NTSV C-section rate weighs more than episiotomy rate in Labor & Delivery).

### Composite ACOG Score

Weighted average across domains:

| Domain | Default Weight | Rationale |
|---|---|---|
| Labor & Delivery | 25% | Highest volume, most measurable |
| Prenatal Care | 20% | Foundational to outcomes |
| Maternal Safety | 20% | Highest stakes |
| Postpartum Care | 15% | Growing emphasis per ACOG |
| Gynecologic Care | 10% | Separate from obstetric scope |
| Equity & Mental Health | 10% | Emerging priority, less data |

```
composite = sum(domain_score_i * domain_weight_i)
```

### Coverage Transparency

Every score includes a coverage percentage — fraction of guidelines with T1/T2 data vs. T3/no data. Example: "Labor & Delivery: 82/100, based on 7 of 10 guidelines (70% hard/proxy data coverage)."

---

## 4. Data Pipeline Architecture

### Overview

Python-based pipeline with three stages:

```
[Data Sources] -> Collect -> [Raw Store] -> Transform -> [Standardized Store] -> Score -> [Score Store] -> Push -> [Supabase]
```

### Stage 1: Collect

One ingestion adapter per data source. Each handles the source's specific format and writes raw data to local storage.

**Working by March 27:**
- Leapfrog adapter — hospital survey results for MA
- CMS Care Compare adapter — via API
- CDC WONDER adapter — birth data API
- NPPES adapter — NPI registry download for MA OB/GYNs

**Stubbed (schema defined, sample data):**
- CHIA case mix adapter
- HEDIS/MassHealth adapter
- MPQC adapter
- Self-attestation adapter

### Stage 2: Transform

Normalizes raw data into a common entity model and metric record format:

**Entity Model:**
```
Facility (hospital)
  +-- Practice (group)
       +-- Provider (individual doctor)
```

**Metric Record:**
```json
{
  "entity_id": "string (NPI or CCN)",
  "entity_type": "facility | practice | provider",
  "entity_name": "string",
  "guideline_id": "string (e.g., ACOG-OCC-1)",
  "domain": "labor_delivery | prenatal | maternal_safety | postpartum | gynecologic | equity_mental_health",
  "metric_value": "number",
  "metric_unit": "string (e.g., percent, boolean, count)",
  "data_tier": "T1 | T2 | T3",
  "data_source": "string",
  "reporting_period": "string (e.g., 2024-Q4)",
  "benchmark_value": "number",
  "benchmark_source": "string"
}
```

### Stage 3: Score

1. Convert each metric record to a 0-100 raw score
2. Apply tier multiplier
3. Roll up into domain scores
4. Compute composite score
5. Attach coverage transparency metadata

### Score Inheritance Rules

1. **Facility scores** — computed directly from source data (most complete)
2. **Provider scores** — use provider-specific data where available; inherit facility score where not, flagged as `facility-derived`
3. **Practice scores** — aggregate of member provider scores

### Score Basis Transparency

Every score carries a `score_basis` field:

| Value | Meaning |
|---|---|
| `direct` | Computed from entity-specific data |
| `facility-derived` | Inherited from parent facility |
| `aggregated` | Rolled up from child entities |
| `self-reported` | From provider attestation |

---

## 5. Storage

### Local: SQLite

Working database for the pipeline — raw data, transforms, intermediate calculations.

### Output: Supabase

Published scores that the marketplace can query directly.

**Core Tables:**

| Table | Key Fields |
|---|---|
| **providers** | `npi`, `name`, `specialty`, `facility_npi`, `practice_npi`, `composite_score`, `domain_scores` (JSONB), `score_basis`, `coverage_pct`, `last_scored_at` |
| **practices** | `npi`, `name`, `facility_npi`, `composite_score`, `domain_scores` (JSONB), `provider_count`, `coverage_pct`, `last_scored_at` |
| **facilities** | `ccn`, `npi`, `name`, `composite_score`, `domain_scores` (JSONB), `coverage_pct`, `last_scored_at` |
| **guideline_scores** | `entity_id`, `entity_type`, `guideline_id`, `domain`, `raw_score`, `adjusted_score`, `data_tier`, `score_basis`, `metric_value`, `benchmark_value` |
| **guidelines_catalog** | `guideline_id`, `domain`, `acog_document`, `metric_name`, `metric_unit`, `scoring_method`, `benchmark_value`, `data_tier`, `data_source`, `applies_to` |

The pipeline's final step pushes scored data to Supabase via the Python client.

---

## 6. CLI Tool

The prototype includes a CLI for running the pipeline and querying results:

- `python cli.py collect` — run all working adapters, ingest raw data
- `python cli.py transform` — normalize to entity model and metric records
- `python cli.py score` — compute all scores
- `python cli.py push` — publish scores to Supabase
- `python cli.py run` — execute full pipeline (collect + transform + score + push)
- `python cli.py query <npi_or_name>` — look up scores for an entity
- `python cli.py export <npi_or_name> --format json|csv` — export scorecard

### Example Output

```
Brigham and Women's Hospital (CCN: 220110)
============================================
ACOG Composite Score: 78/100  (Coverage: 62%)

  Labor & Delivery:       82/100  (7/10 guidelines, 5 T1, 1 T2, 1 T3)
  Prenatal Care:          75/100  (6/10 guidelines, 3 T1, 2 T2, 1 T3)
  Maternal Safety:        80/100  (5/8 guidelines, 3 T1, 2 T2)
  Postpartum Care:        71/100  (4/6 guidelines, 2 T1, 1 T2, 1 T3)
  Gynecologic Care:       --      (insufficient data)
  Equity & Mental Health:  68/100 (3/5 guidelines, 1 T1, 1 T2, 1 T3)
```

---

## 7. Prototype Scope (March 27 Deadline)

### In Scope

| Deliverable | Description |
|---|---|
| ACOG guideline catalog | All ~45 guidelines documented with metric, tier, source, benchmark |
| Scoring methodology | Formulas, weights, tier multipliers — fully defined and implemented |
| 3 working data adapters | Leapfrog, CMS Care Compare, CDC WONDER — pulling real MA data |
| NPPES adapter | Provider-to-facility linking for MA OB/GYNs |
| Stubbed adapters | CHIA, HEDIS, MPQC, self-attestation — schema defined, sample data |
| Scoring engine | Computes all scores from raw data through composite |
| SQLite local database | Stores raw data, metrics, and intermediate scores |
| Supabase output database | Providers, practices, facilities with scores — queryable by marketplace |
| CLI tool | Run pipeline, query scores, export reports |
| Entity resolution | NPPES-based facility/provider linking for MA OB/GYNs |

### Out of Scope

- Web UI or dashboard
- The other 4 scoring metrics (peer comparison, volume/adequacy, billing quality, peer diversity)
- States other than Massachusetts
- Specialties other than OB/GYN
- Automated data refresh scheduling
- User authentication or access control
