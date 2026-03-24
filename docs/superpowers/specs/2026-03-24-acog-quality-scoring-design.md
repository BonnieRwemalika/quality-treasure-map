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
- Committee Opinion #825 — Importance of Social Determinants of Health and Implicit Bias (implicit bias training)
- Committee Opinion #726 — Health Literacy (patient communication documentation)

**Note:** Committee Opinion #757 (Perinatal Depression Screening) is scored under **Postpartum Care** only, not duplicated across domains.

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

### Guideline-to-Source Mapping

| Guideline | Primary Source | Tier | Backup Source |
|---|---|---|---|
| NTSV C-section rate | Leapfrog | T1 | CMS Care Compare |
| Episiotomy rate | Leapfrog | T1 | — |
| VBAC attempt/success rate | CHIA case mix | T1 | CDC WONDER (state-level proxy, T2) |
| 3rd/4th degree laceration rate | CHIA case mix | T1 | — |
| Severe maternal morbidity | CMS Care Compare (PC-07) | T1 | — |
| Exclusive breast milk feeding | Joint Commission (PC-05) | T1 | — |
| Unexpected newborn complications | Joint Commission (PC-06) | T1 | — |
| Prenatal care timeliness | HEDIS PPC | T1 | CDC WONDER (proxy, T2) |
| Postpartum visit completion | HEDIS PPC | T1 | — |
| Depression screening rate | HEDIS PRS-E | T1 | — |
| Cervical cancer screening | HEDIS CCS | T1 | — |
| Postpartum contraceptive care | HEDIS CCP | T1 | — |
| GDM screening rate | CHIA case mix | T1 | Self-attestation (T3) |
| Preeclampsia aspirin prophylaxis | CHIA case mix | T2 (proxy via Dx codes) | Self-attestation (T3) |
| Antenatal corticosteroid rate | CHIA case mix | T1 | Self-attestation (T3) |
| Hemorrhage protocol use | MPQC | T1 | Self-attestation (T3) |
| VTE risk assessment | Self-attestation | T3 | — |
| Severe HTN time-to-treatment | MPQC | T1 | Self-attestation (T3) |
| QBL measurement rate | MPQC | T1 | Self-attestation (T3) |
| Minimally invasive hysterectomy rate | CHIA case mix | T1 | Self-attestation (T3) |
| Racial disparity stratification | Self-attestation | T3 | — |
| Opioid screening (SBIRT) | Self-attestation | T3 | — |

Guidelines not listed above default to T3 (self-attestation) until a data source is identified.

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

**Prototype simplification:** All clinical weights within a domain default to **1.0** (equal weight). This eliminates the need to research and justify ~45 individual weights before the deadline. Weights can be refined later with clinical advisor input.

### Scoring Curves

For threshold-based scoring, the formula is:

```
If metric_value <= target:
    raw_score = 100
Else:
    raw_score = max(0, 100 - ((metric_value - target) / (worst - target)) * 100)
```

For "higher is better" metrics (e.g., screening rates), the formula inverts:

```
If metric_value >= target:
    raw_score = 100
Else:
    raw_score = max(0, 100 - ((target - metric_value) / (target - worst)) * 100)
```

Where `target` is the ACOG benchmark and `worst` is the value at which the score hits 0. Each guideline's `target`, `worst`, and direction are defined in the Guideline Scoring Parameters table (Appendix A).

For percentile-based scoring:

```
raw_score = (1 - percentile_rank) * 100   (for "lower is better" metrics)
raw_score = percentile_rank * 100          (for "higher is better" metrics)
```

The population for percentile calculation is all MA facilities with data for that metric.

For binary scoring: Yes/compliant = 100, No = 0.

### Missing Data Handling

- A **domain score** is computed only if at least 2 guidelines within that domain have T1 or T2 data. Otherwise the domain is marked "insufficient data."
- When a domain has insufficient data, its **weight is redistributed proportionally** to the scored domains for the composite calculation. Example: if Gynecologic Care (10%) has insufficient data, the remaining 5 domains' weights are scaled up proportionally to sum to 100%.
- A **composite score** requires at least 3 domains with sufficient data. Otherwise the entity is marked "unscored."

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

**Working by March 27 (4 adapters):**
- Leapfrog adapter — hospital survey results for MA (quality data)
- CMS Care Compare adapter — via API (quality data)
- CDC WONDER adapter — birth data API (quality data)
- NPPES adapter — NPI registry download for MA OB/GYNs (entity resolution, not quality data)

**Error handling:** Adapter failures are logged and the pipeline continues with available sources. Failed adapters produce zero metric records for their guidelines — those guidelines are treated as "no data" in scoring.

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

### Entity Resolution via NPPES

NPPES is used to link providers to facilities, not to score quality. The matching logic:

1. Download NPPES monthly data dissemination file, filter to MA + taxonomy codes for OB/GYN (207V00000X, 207VG0400X, 207VX0201X)
2. For individual providers (NPI Type 1): extract practice address and organization NPI affiliation
3. Match organization NPI to facility CCN using CMS Provider of Services file (crosswalk from NPI to CCN)
4. For the prototype, use **address matching** as fallback when NPI affiliation is missing — match provider practice address to facility address
5. Unresolved providers are flagged for manual review

**Prototype simplification:** Focus entity resolution on the ~70 MA hospitals with L&D units and their affiliated OB/GYN providers. Practice-level grouping is a stretch goal — for the prototype, providers are linked directly to facilities.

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
| **guidelines_catalog** | `guideline_id`, `domain`, `acog_document`, `metric_name`, `metric_unit`, `scoring_method`, `benchmark_value`, `worst_value`, `clinical_weight`, `data_tier`, `data_source`, `applies_to` |

**`domain_scores` JSONB structure:**
```json
{
  "labor_delivery": {"score": 82, "coverage_pct": 70, "guideline_count": 7, "t1": 5, "t2": 1, "t3": 1},
  "prenatal": {"score": 75, "coverage_pct": 60, "guideline_count": 6, "t1": 3, "t2": 2, "t3": 1},
  ...
}
```

**Reporting period alignment:** Different sources report on different cadences (Leapfrog: annual, CMS: calendar year, HEDIS: annual). The system uses the most recent available data from each source and stores the `reporting_period` per metric record. No cross-source period alignment is enforced for the prototype — the `last_scored_at` timestamp on the entity reflects when scoring ran, not the data vintage.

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

## 7. Process Walkthrough Web App

A Next.js web application that visualizes the entire scoring pipeline as an interactive, step-by-step walkthrough. Inspired by the decision-tree format at the reference app.

### Purpose

Transparency and reproducibility. Employers, providers, and internal stakeholders can see exactly how a score is produced — what data goes in, how it's transformed, and how scores are calculated.

### Layout

- **Left sidebar:** Step navigation (Step 1: Collect, Step 2: Transform, Step 3: Score) with active state highlighting. When a step is open, the sidebar expands to show a "How to Reproduce" panel with:
  - Why the step exists
  - What data sources feed into it
  - Column definitions for every dataset used
  - The logic/formulas applied
  - Links to raw data sources
- **Main content area:** Interactive view of the step's data and output

### Step 1: Collect (Data Ingestion)

**Main area displays:**
- Cards for each data source (Leapfrog, CMS, CDC WONDER, NPPES, plus stubbed sources grayed out)
- Each card shows: source name, data type, coverage level, number of records pulled, last fetched date
- Click a card to see the raw dataset preview (first 20 rows) with column descriptions

**Sidebar "How to Reproduce" shows:**
- Why: "Raw data must be collected from public health data sources before scoring"
- For each source: URL, access method (API/download/request), update frequency
- Column definitions for each dataset (e.g., Leapfrog: `hospital_name`, `state`, `ntsv_csection_rate`, `episiotomy_rate`, etc.)
- Code snippet or command to reproduce the collection

### Step 2: Transform (Normalization)

**Main area displays:**
- Entity model visualization: Facilities → Practices → Providers hierarchy
- Metric records table: the standardized format with entity, guideline, metric value, tier, source
- Filter by entity, domain, or data tier
- Before/after view: raw source columns → standardized metric record

**Sidebar "How to Reproduce" shows:**
- Why: "Different sources use different formats. This step normalizes everything into a common entity/metric model"
- Entity resolution logic (how providers are linked to facilities)
- Column mapping from each source to the standardized metric record format
- Data tier assignment rules

### Step 3: Score (Calculation)

**Main area displays:**
- Searchable provider/facility list with composite scores
- Click an entity to drill down: composite → domain scores → individual guideline scores
- Each guideline score shows: raw metric value, benchmark, scoring method, tier multiplier, adjusted score
- Coverage transparency badges on every score
- Visual score breakdown (bar chart or similar)

**Sidebar "How to Reproduce" shows:**
- Why: "Normalized metrics are scored against ACOG benchmarks and rolled up into domain and composite scores"
- Scoring formulas (threshold-based, percentile-based, binary)
- Domain weights table
- Tier multiplier table
- Missing data handling rules
- Example calculation walkthrough for one entity

### Data Source for the Web App

- **Step 3 (Score)** queries Supabase directly for scored output
- **Step 1 (Collect) and Step 2 (Transform)** use **static JSON snapshot files** generated by the pipeline and bundled with the app. This avoids needing to store raw/intermediate data in Supabase.
- The CLI command `python cli.py export-snapshots` generates these JSON files for the webapp

### Additional Pages (Stretch Goals)

These are nice-to-have if time allows after the core 3-step walkthrough:

- **Provider/Practice Lookup:** Search by name or NPI, view full scorecard pulled from Supabase
- **ACOG Guidelines Catalog:** Browsable list of all ~45 guidelines with ACOG document references, metrics, tiers, and data sources
- **Data Sources:** Overview of all sources with availability status, freshness, and coverage

### Tech Stack

- **Next.js** (React) with App Router
- **Tailwind CSS** for styling
- **Supabase client** for querying scores directly from the output database
- **Deployed to Vercel**

---

## 8. Prototype Scope (March 27 Deadline)

### In Scope

| Deliverable | Description |
|---|---|
| ACOG guideline catalog | All ~45 guidelines documented with metric, tier, source, benchmark, scoring parameters |
| Scoring methodology | Formulas, weights, tier multipliers, scoring curves — fully defined and implemented |
| 3 working quality data adapters | Leapfrog, CMS Care Compare, CDC WONDER — pulling real MA data |
| NPPES entity resolution adapter | Provider-to-facility linking for MA OB/GYNs |
| Stubbed adapters | CHIA, HEDIS, MPQC, self-attestation — schema defined, sample data |
| Scoring engine | Computes all scores from raw data through composite |
| SQLite local database | Stores raw data, metrics, and intermediate scores |
| Supabase output database | Providers, practices, facilities with scores — queryable by marketplace |
| CLI tool | Run pipeline, query scores, export reports |
| Process walkthrough web app | Next.js app showing Step 1/2/3 with datasets, sidebar explanations, and score lookup. Deployed to Vercel |

### Out of Scope

- The other 4 scoring metrics (peer comparison, volume/adequacy, billing quality, peer diversity)
- States other than Massachusetts
- Specialties other than OB/GYN
- Automated data refresh scheduling
- User authentication or access control
- Practice-level entity grouping (stretch goal — prototype links providers directly to facilities)

---

## Appendix A: Guideline Scoring Parameters (Representative Sample)

Full parameters for all ~45 guidelines will be defined in a `guidelines_catalog.json` config file. **This file must be completed as a Day 1 task before the scoring engine can run.** Below is a representative sample:

| Guideline ID | Metric | Scoring Method | Target | Worst | Direction |
|---|---|---|---|---|---|
| ACOG-OCC-1 | NTSV C-section rate (%) | Threshold | 23.9 | 40.0 | Lower is better |
| ACOG-PB-205 | VBAC attempt rate (%) | Threshold | 60.0 | 20.0 | Higher is better |
| ACOG-PB-198 | 3rd/4th degree laceration rate (%) | Threshold | 3.0 | 8.0 | Lower is better |
| ACOG-PB-190 | GDM screening rate (%) | Threshold | 95.0 | 70.0 | Higher is better |
| ACOG-PB-222 | Aspirin prophylaxis rate (%) | Threshold | 90.0 | 50.0 | Higher is better |
| ACOG-PB-183 | Hemorrhage protocol in place | Binary | — | — | Yes = 100 |
| ACOG-CO-757 | Depression screening rate (%) | Threshold | 90.0 | 50.0 | Higher is better |
| ACOG-CO-736 | Postpartum visit completion (%) | Threshold | 90.0 | 60.0 | Higher is better |
| ACOG-PB-168 | Cervical cancer screening rate (%) | Threshold | 85.0 | 50.0 | Higher is better |
| ACOG-CO-701 | Minimally invasive hysterectomy rate (%) | Threshold | 70.0 | 30.0 | Higher is better |
| CMS-PC-07 | Severe maternal morbidity rate (per 10k) | Percentile | — | — | Lower is better |
| TJC-PC-06 | Unexpected newborn complications (per 1k) | Percentile | — | — | Lower is better |

**Note on "Higher is better" threshold scoring:** The formula inverts:
```
If metric_value >= target:
    raw_score = 100
Else:
    raw_score = max(0, 100 - ((target - metric_value) / (target - worst)) * 100)
```
