-- Migration 3: Create state_adapters table
CREATE TABLE IF NOT EXISTS state_adapters (
    state_code        TEXT PRIMARY KEY,
    state_name        TEXT NOT NULL,
    adapter_status    TEXT NOT NULL DEFAULT 'planned' CHECK (adapter_status IN ('active', 'national_only', 'planned')),
    sources_available JSONB DEFAULT '[]',
    facility_count    INTEGER DEFAULT 0,
    provider_count    INTEGER DEFAULT 0,
    last_run_at       TIMESTAMPTZ
);

-- RLS
ALTER TABLE state_adapters ENABLE ROW LEVEL SECURITY;
CREATE POLICY "Public read state_adapters" ON state_adapters FOR SELECT USING (true);
CREATE POLICY "Service write state_adapters" ON state_adapters FOR ALL USING (auth.role() = 'service_role');

-- Seed MA as active
INSERT INTO state_adapters (state_code, state_name, adapter_status)
VALUES ('MA', 'Massachusetts', 'active')
ON CONFLICT DO NOTHING;
