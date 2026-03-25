export interface DomainScore {
  score: number;
  coverage_pct: number;
  guideline_count: number;
  t1: number;
  t2: number;
  t3: number;
}

export interface Facility {
  ccn: string;
  npi: string;
  name: string;
  state: string;
  composite_score: number | null;
  domain_scores: Record<string, DomainScore>;
  coverage_pct: number | null;
  score_basis: string;
  last_scored_at: string;
}

export interface Provider {
  npi: string;
  name: string;
  specialty: string;
  state: string;
  composite_score: number | null;
  domain_scores: Record<string, DomainScore>;
  score_basis: string;
  coverage_pct: number | null;
}

export interface StateAdapter {
  state_code: string;
  state_name: string;
  adapter_status: "active" | "national_only" | "planned";
  sources_available: string[];
  facility_count: number;
  provider_count: number;
  last_run_at: string | null;
}

export interface ProviderAffiliation {
  provider_npi: string;
  facility_ccn: string;
  affiliation_weight: number;
  source: string;
  confidence: number;
}

export interface MetricRecord {
  entity_id: string;
  entity_type: string;
  entity_name: string;
  guideline_id: string;
  domain: string;
  metric_value: number;
  metric_unit: string;
  data_tier: string;
  data_source: string;
  reporting_period: string;
  benchmark_value: number | null;
  benchmark_source: string | null;
}

export interface DataSource {
  name: string;
  record_count: number;
  columns: string[];
  sample_rows: Record<string, unknown>[];
}

export interface ReproduceStep {
  why: string;
  sources?: Array<{
    name: string;
    url: string;
    access_method: string;
    update_frequency?: string;
    columns?: Record<string, string>;
  }>;
  columns?: Record<string, string>;
  transformations?: string[];
  scoring_formulas?: Record<string, string>;
  tier_multipliers?: Record<string, number>;
  domain_weights?: Record<string, number>;
  reproduce_command?: string;
}

export interface ReproduceContent {
  step1: ReproduceStep;
  step2: ReproduceStep;
  step3: ReproduceStep;
}

export interface EntityScore {
  entity_id: string;
  entity_type: string;
  entity_name: string;
  composite_score: number | null;
  domain_scores: Record<string, DomainScore>;
  coverage_pct: number | null;
  score_basis: string;
  scored_at: string;
}
