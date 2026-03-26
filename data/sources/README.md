# Data Sources

All datasets used to score MA OB/GYN providers against ACOG guidelines. Downloaded March 25, 2026.

## Currently Active (5 sources)

| # | File | Source | Records | Tier | Used For |
|---|---|---|---|---|---|
| 1 | `nppes_ma_obgyn.json` | [NPPES NPI Registry](https://npiregistry.cms.hhs.gov/) | 692 MA OB/GYN providers | N/A | Entity resolution — links providers to hospitals |
| 2 | `cms_hospital_info.csv` | [CMS Hospital General Info](https://data.cms.gov/provider-data/dataset/xubh-q36u) | 5,426 US hospitals (84 MA) | N/A | Entity resolution — hospital CCN, address, type |
| 3 | `cms_care_compare_ma.json` | [CMS Care Compare](https://www.medicare.gov/care-compare/) | 1,300 MA quality measures | T1 | Maternal safety — patient safety indicators (PSI scores) |
| 4 | `ma_dph_birth_report_2022.pdf` | [MA DPH Vital Records](https://www.mass.gov/vital-records-data-and-publications) | 40+ facilities, 53 pages | T1 | C-section rates, VBAC rates, prenatal care, birth outcomes |
| 5 | `masshealth_eqr_2024.pdf` | [MassHealth Quality Reports](https://www.mass.gov/info-details/masshealth-quality-reports-and-resources) | MCO-level HEDIS rates | T2 | Prenatal/postpartum care timeliness |

## Planned (to be added later)

| # | Source | What It Adds | Tier | Status |
|---|---|---|---|---|
| 6 | CHIA Case Mix | Provider-level procedure data (C-section, laceration, screening rates) | T1 | Requires data request application |
| 7 | MassHealth HEDIS (raw tables) | Postpartum visit, depression screening, contraceptive care, cervical screening | T2 | Request from MassHealth Quality Office |

## Data Quality Tiers

- **T1 (Direct Measurement)** — Independently measured and audited. Counts at full weight (1.0x).
- **T2 (Proxy Measure)** — Real data but applied as an approximation. Counts at 75% weight (0.75x).
- **T3 (Self-Reported)** — Provider/facility reported it themselves. Counts at 50% weight (0.5x).
