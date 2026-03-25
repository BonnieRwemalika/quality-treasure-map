-- Migration 4: Drop legacy facility_npi column
-- Run ONLY after all providers have provider_affiliations rows
DROP INDEX IF EXISTS idx_providers_facility;
ALTER TABLE providers DROP COLUMN IF EXISTS facility_npi;
