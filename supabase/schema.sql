-- ACOG Quality Scoring System — Supabase Schema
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

-- Row Level Security
ALTER TABLE facilities ENABLE ROW LEVEL SECURITY;
ALTER TABLE providers ENABLE ROW LEVEL SECURITY;
ALTER TABLE practices ENABLE ROW LEVEL SECURITY;
ALTER TABLE guideline_scores ENABLE ROW LEVEL SECURITY;
ALTER TABLE guidelines_catalog ENABLE ROW LEVEL SECURITY;

-- Public read access (anon key)
CREATE POLICY "Public read facilities" ON facilities FOR SELECT USING (true);
CREATE POLICY "Public read providers" ON providers FOR SELECT USING (true);
CREATE POLICY "Public read practices" ON practices FOR SELECT USING (true);
CREATE POLICY "Public read guideline_scores" ON guideline_scores FOR SELECT USING (true);
CREATE POLICY "Public read guidelines_catalog" ON guidelines_catalog FOR SELECT USING (true);

-- Service role writes only
CREATE POLICY "Service write facilities" ON facilities FOR ALL USING (auth.role() = 'service_role');
CREATE POLICY "Service write providers" ON providers FOR ALL USING (auth.role() = 'service_role');
CREATE POLICY "Service write practices" ON practices FOR ALL USING (auth.role() = 'service_role');
CREATE POLICY "Service write guideline_scores" ON guideline_scores FOR ALL USING (auth.role() = 'service_role');
CREATE POLICY "Service write guidelines_catalog" ON guidelines_catalog FOR ALL USING (auth.role() = 'service_role');

-- Indexes
CREATE INDEX IF NOT EXISTS idx_providers_facility ON providers(facility_npi);
CREATE INDEX IF NOT EXISTS idx_guideline_scores_entity ON guideline_scores(entity_id);
CREATE INDEX IF NOT EXISTS idx_guideline_scores_domain ON guideline_scores(domain);

-- ---------------------------------------------------------------------------
-- Raw Data Sources — flexible table for all ingested source data
-- ---------------------------------------------------------------------------

CREATE TABLE IF NOT EXISTS raw_data_sources (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    source_name TEXT NOT NULL,           -- 'dph_birth_report', 'cms_hospital_info', 'nppes', 'cms_care_compare', 'masshealth_eqr'
    source_year TEXT,                    -- '2022', '2024'
    entity_id TEXT,                      -- facility CCN, provider NPI, or MCO name
    entity_type TEXT,                    -- 'facility', 'provider', 'mco'
    entity_name TEXT,                    -- hospital/provider/MCO name
    entity_location TEXT,               -- city or address
    measure_id TEXT,                     -- metric identifier
    measure_name TEXT,                   -- human-readable measure name
    measure_value REAL,                  -- the numeric value
    measure_unit TEXT,                   -- 'percent', 'count', 'rate'
    measure_denominator INTEGER,         -- sample size where available
    additional_data JSONB DEFAULT '{}',  -- any extra fields
    ingested_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(source_name, entity_id, measure_id)
);

ALTER TABLE raw_data_sources ENABLE ROW LEVEL SECURITY;
CREATE POLICY "Public read raw_data_sources" ON raw_data_sources FOR SELECT USING (true);
CREATE POLICY "Service write raw_data_sources" ON raw_data_sources FOR ALL USING (auth.role() = 'service_role');
CREATE INDEX idx_raw_data_source ON raw_data_sources(source_name);
CREATE INDEX idx_raw_data_entity ON raw_data_sources(entity_id);
