-- Migration 2: Create provider_affiliations table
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

-- RLS
ALTER TABLE provider_affiliations ENABLE ROW LEVEL SECURITY;
CREATE POLICY "Public read provider_affiliations" ON provider_affiliations FOR SELECT USING (true);
CREATE POLICY "Service write provider_affiliations" ON provider_affiliations FOR ALL USING (auth.role() = 'service_role');

-- Indexes
CREATE INDEX IF NOT EXISTS idx_affiliations_provider ON provider_affiliations(provider_npi);
CREATE INDEX IF NOT EXISTS idx_affiliations_facility ON provider_affiliations(facility_ccn);
