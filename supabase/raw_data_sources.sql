-- Raw Data Sources table for ACOG Quality Scoring Pipeline
-- Run this in the Supabase SQL Editor:
-- https://supabase.com/dashboard/project/eyvtwqmafuzrjecyoiqh/sql/new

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
