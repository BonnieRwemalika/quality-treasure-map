-- Migration 1: Add state columns to facilities and providers
ALTER TABLE facilities ADD COLUMN IF NOT EXISTS state TEXT NOT NULL DEFAULT 'MA';
ALTER TABLE providers ADD COLUMN IF NOT EXISTS state TEXT NOT NULL DEFAULT 'MA';
CREATE INDEX IF NOT EXISTS idx_facilities_state ON facilities(state);
CREATE INDEX IF NOT EXISTS idx_providers_state ON providers(state);
