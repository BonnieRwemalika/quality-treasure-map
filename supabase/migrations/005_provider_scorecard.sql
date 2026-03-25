-- Migration 5: Flat provider scorecard table for easy querying
-- One row per provider with all scores denormalized as columns

CREATE TABLE IF NOT EXISTS provider_scorecard (
    -- Provider info
    name_provider           TEXT NOT NULL,
    npi_provider            TEXT PRIMARY KEY,
    state                   TEXT NOT NULL DEFAULT 'MA',
    specialty               TEXT DEFAULT 'OB/GYN',
    score_basis             TEXT DEFAULT 'facility-derived',

    -- Overall ACOG score
    overall_acog_score      REAL,
    overall_coverage_pct    REAL,

    -- Domain 1: Labor & Delivery (25% weight)
    labor_delivery_score    REAL,
    labor_delivery_weight   REAL DEFAULT 0.25,
    labor_delivery_guidelines TEXT DEFAULT 'ACOG Obstetric Care Consensus #1 (NTSV C-section rate), Practice Bulletin #205 (VBAC rate), Practice Bulletin #198 (episiotomy rate)',

    -- Individual guideline scores within Labor & Delivery
    ntsv_csection_score     REAL,       -- ACOG-OCC-1: NTSV C-section rate
    ntsv_csection_value     REAL,       -- Raw metric value
    vbac_rate_score         REAL,       -- ACOG-PB-205: VBAC attempt rate
    vbac_rate_value         REAL,
    episiotomy_score        REAL,       -- ACOG-PB-198-EPIS: Episiotomy rate
    episiotomy_value        REAL,

    -- Domain 2: Prenatal Care (20% weight)
    prenatal_score          REAL,
    prenatal_weight         REAL DEFAULT 0.20,
    prenatal_guidelines     TEXT DEFAULT 'ACOG prenatal care timing, Practice Bulletin #171 (preterm birth proxy), low birthweight outcome',

    -- Individual guideline scores within Prenatal Care
    prenatal_timing_score   REAL,       -- ACOG-PRENATAL-TIMING: first trimester care
    prenatal_timing_value   REAL,
    preterm_birth_score     REAL,       -- ACOG-PB-171-PROXY: preterm birth rate
    preterm_birth_value     REAL,
    low_birthweight_score   REAL,       -- ACOG-OUTCOME-LBW: low birthweight rate
    low_birthweight_value   REAL,

    -- Domain 3: Maternal Safety (20% weight)
    maternal_safety_score   REAL,
    maternal_safety_weight  REAL DEFAULT 0.20,
    maternal_safety_guidelines TEXT DEFAULT 'CMS PC-07 (severe maternal morbidity), TJC PC-06 (unexpected newborn complications)',

    -- Individual guideline scores within Maternal Safety
    severe_morbidity_score  REAL,       -- CMS-PC-07: severe maternal morbidity
    severe_morbidity_value  REAL,
    newborn_complications_score REAL,   -- TJC-PC-06: unexpected newborn complications
    newborn_complications_value REAL,

    -- Domain 4: Postpartum Care (15% weight)
    postpartum_score        REAL,
    postpartum_weight       REAL DEFAULT 0.15,
    postpartum_guidelines   TEXT DEFAULT 'TJC PC-05 (exclusive breast milk feeding)',

    -- Individual guideline scores within Postpartum
    breastfeeding_score     REAL,       -- TJC-PC-05: exclusive breast milk feeding
    breastfeeding_value     REAL,

    -- Domain 5: Gynecologic Care (10% weight)
    gynecologic_score       REAL,
    gynecologic_weight      REAL DEFAULT 0.10,
    gynecologic_guidelines  TEXT DEFAULT 'Practice Bulletin #168 (cervical cancer screening), Committee Opinion #701 (minimally invasive hysterectomy)',

    -- Domain 6: Equity & Mental Health (10% weight)
    equity_mental_health_score REAL,
    equity_mental_health_weight REAL DEFAULT 0.10,
    equity_mental_health_guidelines TEXT DEFAULT 'Committee Opinion #649 (racial disparity tracking), Committee Opinion #757 (perinatal depression screening)',

    -- Affiliated facilities
    primary_facility_name   TEXT,
    primary_facility_ccn    TEXT,
    affiliated_facilities   JSONB DEFAULT '[]',  -- [{name, ccn, weight, score}]

    -- Metadata
    last_scored_at          TIMESTAMPTZ DEFAULT NOW()
);

ALTER TABLE provider_scorecard ENABLE ROW LEVEL SECURITY;
CREATE POLICY "Public read provider_scorecard" ON provider_scorecard FOR SELECT USING (true);
CREATE POLICY "Service write provider_scorecard" ON provider_scorecard FOR ALL USING (auth.role() = 'service_role');
CREATE INDEX IF NOT EXISTS idx_scorecard_state ON provider_scorecard(state);
CREATE INDEX IF NOT EXISTS idx_scorecard_score ON provider_scorecard(overall_acog_score DESC NULLS LAST);
