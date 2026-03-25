# National Expansion Frontend — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add state selector, provider view, and coverage dashboard to the existing Next.js webapp so it supports the multi-state national expansion.

**Architecture:** Add a state selector dropdown to the page header. Add a Providers tab to Step 3. Add a /coverage page showing state rollout status. All data comes from Supabase queries filtered by state.

**Tech Stack:** Next.js 14 (App Router), TypeScript, Tailwind CSS, @supabase/supabase-js

**Spec:** `docs/superpowers/specs/2026-03-25-national-expansion-design.md` (Section 8: Webapp Changes)

---

## File Structure

```
webapp/src/
├── lib/
│   ├── types.ts              # Modified: add state field, StateAdapter, ProviderAffiliation types
│   └── supabase.ts           # Unchanged
├── components/
│   ├── StateSelector.tsx      # NEW: dropdown to pick state
│   ├── ProviderList.tsx       # NEW: searchable provider list with scores
│   ├── ProviderDetail.tsx     # NEW: provider score breakdown with affiliated facilities
│   ├── Step3Content.tsx       # Modified: add Facilities/Providers tab toggle
│   └── ScoreBreakdown.tsx     # Unchanged (reused for both facility and provider)
├── app/
│   ├── page.tsx               # Modified: add StateSelector
│   ├── step/[id]/
│   │   └── StepPageClient.tsx # Modified: pass selected state to Step3Content
│   └── coverage/
│       └── page.tsx           # NEW: coverage dashboard page
└── data/
    └── step3-scores.json      # Unchanged (static fallback)
```

---

## Task 1: Types and State Selector Component

**Files:**
- Modify: `webapp/src/lib/types.ts`
- Create: `webapp/src/components/StateSelector.tsx`

- [ ] **Step 1: Update types.ts**

Add these interfaces to the end of `webapp/src/lib/types.ts`:

```typescript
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
```

Update `Facility` interface — add `state`:
```typescript
export interface Facility {
  ccn: string;
  npi: string;
  name: string;
  composite_score: number | null;
  domain_scores: Record<string, DomainScore>;
  coverage_pct: number | null;
  score_basis: string;
  state: string;           // NEW
  last_scored_at: string;
}
```

Update `Provider` interface — replace `facility_npi` with `state`:
```typescript
export interface Provider {
  npi: string;
  name: string;
  specialty: string;
  composite_score: number | null;
  domain_scores: Record<string, DomainScore>;
  score_basis: string;
  coverage_pct: number | null;
  state: string;           // NEW (replaces facility_npi)
}
```

- [ ] **Step 2: Create StateSelector component**

```tsx
// webapp/src/components/StateSelector.tsx
"use client";

import { useEffect, useState } from "react";
import { supabase } from "@/lib/supabase";
import type { StateAdapter } from "@/lib/types";

interface StateSelectorProps {
  selected: string;
  onChange: (stateCode: string) => void;
}

export default function StateSelector({ selected, onChange }: StateSelectorProps) {
  const [states, setStates] = useState<StateAdapter[]>([]);

  useEffect(() => {
    async function load() {
      const { data } = await supabase
        .from("state_adapters")
        .select("*")
        .in("adapter_status", ["active", "national_only"])
        .order("state_name");
      if (data) setStates(data);
    }
    load();
  }, []);

  // If Supabase has no data yet, show MA as default
  const options = states.length > 0 ? states : [
    { state_code: "MA", state_name: "Massachusetts", adapter_status: "active" as const,
      sources_available: [], facility_count: 0, provider_count: 0, last_run_at: null }
  ];

  return (
    <select
      className="filter-select"
      value={selected}
      onChange={(e) => onChange(e.target.value)}
      style={{ fontSize: "0.82rem", padding: "0.35rem 0.6rem" }}
    >
      {options.map((s) => (
        <option key={s.state_code} value={s.state_code}>
          {s.state_name} {s.adapter_status === "national_only" ? "(baseline)" : ""}
        </option>
      ))}
    </select>
  );
}
```

- [ ] **Step 3: Build and verify**

Run: `cd webapp && npm run build`
Expected: Compiles with no errors

- [ ] **Step 4: Commit**

```bash
git add webapp/src/lib/types.ts webapp/src/components/StateSelector.tsx
git commit -m "feat: StateSelector component and updated types for national expansion"
```

---

## Task 2: Provider List and Detail Components

**Files:**
- Create: `webapp/src/components/ProviderList.tsx`
- Create: `webapp/src/components/ProviderDetail.tsx`

- [ ] **Step 1: Create ProviderList component**

```tsx
// webapp/src/components/ProviderList.tsx
"use client";

import { useEffect, useState } from "react";
import { supabase } from "@/lib/supabase";
import type { Provider } from "@/lib/types";
import ProviderDetail from "./ProviderDetail";

interface ProviderListProps {
  state: string;
}

function scoreColor(score: number | null): string {
  if (score === null) return "var(--muted)";
  if (score >= 80) return "var(--green)";
  if (score >= 60) return "var(--yellow)";
  return "var(--red)";
}

export default function ProviderList({ state }: ProviderListProps) {
  const [providers, setProviders] = useState<Provider[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [selectedNpi, setSelectedNpi] = useState<string | null>(null);

  useEffect(() => {
    async function load() {
      setLoading(true);
      const { data } = await supabase
        .from("providers")
        .select("*")
        .eq("state", state)
        .order("composite_score", { ascending: false, nullsFirst: false });
      if (data) setProviders(data);
      setLoading(false);
    }
    load();
  }, [state]);

  const filtered = providers.filter((p) =>
    p.name.toLowerCase().includes(search.toLowerCase()) ||
    p.npi.includes(search)
  );

  const selected = providers.find((p) => p.npi === selectedNpi);

  if (loading) return <div style={{ color: "var(--muted)", padding: "1rem" }}>Loading providers...</div>;
  if (providers.length === 0) return <div style={{ color: "var(--muted)", padding: "1rem" }}>No providers found for this state.</div>;

  return (
    <div>
      <div className="filter-row" style={{ marginBottom: "1rem" }}>
        <input
          className="filter-input"
          placeholder="Search by name or NPI..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />
      </div>

      <div style={{ display: "flex", gap: "1.25rem", alignItems: "flex-start" }}>
        {/* Provider list */}
        <div style={{ width: "260px", flexShrink: 0 }}>
          <p className="section-title">Providers ({filtered.length})</p>
          <div className="facility-list" style={{ maxHeight: "500px", overflowY: "auto" }}>
            {filtered.map((p) => (
              <button
                key={p.npi}
                className={`facility-btn ${selectedNpi === p.npi ? "active" : ""}`}
                onClick={() => setSelectedNpi(p.npi === selectedNpi ? null : p.npi)}
              >
                <div className="facility-btn-name">{p.name}</div>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginTop: "0.15rem" }}>
                  <span style={{ fontSize: "0.7rem", color: "var(--muted)" }}>NPI: {p.npi}</span>
                  <span className="facility-btn-score" style={{ color: scoreColor(p.composite_score) }}>
                    {p.composite_score?.toFixed(1) ?? "—"}
                  </span>
                </div>
              </button>
            ))}
          </div>
        </div>

        {/* Provider detail */}
        <div style={{ flex: 1, minWidth: 0 }}>
          {selected ? (
            <ProviderDetail provider={selected} />
          ) : (
            <div className="inner-card" style={{ textAlign: "center", padding: "3rem", color: "var(--muted)" }}>
              Select a provider to see their score breakdown
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
```

- [ ] **Step 2: Create ProviderDetail component**

```tsx
// webapp/src/components/ProviderDetail.tsx
"use client";

import { useEffect, useState } from "react";
import { supabase } from "@/lib/supabase";
import type { Provider, ProviderAffiliation, Facility } from "@/lib/types";
import ScoreBreakdown from "./ScoreBreakdown";

interface ProviderDetailProps {
  provider: Provider;
}

const DOMAIN_LABELS: Record<string, string> = {
  labor_delivery: "Labor & Delivery",
  prenatal: "Prenatal Care",
  maternal_safety: "Maternal Safety",
  postpartum: "Postpartum Care",
  gynecologic: "Gynecologic Care",
  equity_mental_health: "Equity & Mental Health",
};

function scoreColor(score: number | null): string {
  if (score === null) return "var(--muted)";
  if (score >= 80) return "var(--green)";
  if (score >= 60) return "var(--yellow)";
  return "var(--red)";
}

export default function ProviderDetail({ provider }: ProviderDetailProps) {
  const [affiliations, setAffiliations] = useState<(ProviderAffiliation & { facility_name?: string })[]>([]);

  useEffect(() => {
    async function load() {
      const { data: affs } = await supabase
        .from("provider_affiliations")
        .select("*")
        .eq("provider_npi", provider.npi);

      if (affs && affs.length > 0) {
        // Load facility names
        const ccns = affs.map((a: ProviderAffiliation) => a.facility_ccn);
        const { data: facilities } = await supabase
          .from("facilities")
          .select("ccn, name, composite_score")
          .in("ccn", ccns);

        const facilityMap = new Map((facilities ?? []).map((f: Facility) => [f.ccn, f]));
        setAffiliations(affs.map((a: ProviderAffiliation) => ({
          ...a,
          facility_name: (facilityMap.get(a.facility_ccn) as Facility | undefined)?.name ?? a.facility_ccn,
        })));
      } else {
        setAffiliations([]);
      }
    }
    load();
  }, [provider.npi]);

  // Convert Provider to EntityScore shape for ScoreBreakdown reuse
  const entityScore = {
    entity_id: provider.npi,
    entity_type: "provider" as const,
    entity_name: provider.name,
    composite_score: provider.composite_score,
    domain_scores: provider.domain_scores,
    coverage_pct: provider.coverage_pct,
    score_basis: provider.score_basis,
    scored_at: "",
  };

  return (
    <div>
      {/* Provider header */}
      <div className="composite-header" style={{ marginBottom: "1rem" }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start" }}>
          <div>
            <h3 style={{ margin: "0 0 0.25rem", fontSize: "1.1rem", fontWeight: 700 }}>{provider.name}</h3>
            <div style={{ fontSize: "0.78rem", color: "var(--muted)" }}>
              NPI: {provider.npi} · {provider.specialty} · Score basis: {provider.score_basis}
            </div>
          </div>
          <div style={{ textAlign: "right" }}>
            {provider.composite_score != null ? (
              <div className={`composite-score-number ${provider.composite_score >= 80 ? "green" : provider.composite_score >= 60 ? "yellow" : "red"}`}>
                {provider.composite_score.toFixed(1)}
              </div>
            ) : (
              <div style={{ color: "var(--muted)", fontSize: "1.2rem" }}>—</div>
            )}
            <div style={{ fontSize: "0.72rem", color: "var(--muted)" }}>/ 100</div>
          </div>
        </div>
      </div>

      {/* Affiliated facilities */}
      {affiliations.length > 0 && (
        <div style={{ marginBottom: "1rem" }}>
          <p className="section-title">Affiliated Facilities</p>
          {affiliations.map((a) => (
            <div key={a.facility_ccn} className="ds-chip" style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
              <div>
                <div className="ds-chip-name">{a.facility_name}</div>
                <div className="ds-chip-desc">
                  Source: {a.source} · Confidence: {(a.confidence * 100).toFixed(0)}%
                </div>
              </div>
              <div style={{ textAlign: "right" }}>
                <div style={{ fontSize: "0.9rem", fontWeight: 700, color: "var(--accent)" }}>
                  {(a.affiliation_weight * 100).toFixed(0)}%
                </div>
                <div style={{ fontSize: "0.65rem", color: "var(--muted)" }}>weight</div>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Domain breakdown — reuse ScoreBreakdown */}
      <p className="section-title">Domain Scores</p>
      <ScoreBreakdown facility={entityScore} />
    </div>
  );
}
```

- [ ] **Step 3: Build and verify**

Run: `cd webapp && npm run build`

- [ ] **Step 4: Commit**

```bash
git add webapp/src/components/ProviderList.tsx webapp/src/components/ProviderDetail.tsx
git commit -m "feat: ProviderList and ProviderDetail components for provider-level scoring"
```

---

## Task 3: Integrate State Selector and Provider Tab into Step 3

**Files:**
- Modify: `webapp/src/components/Step3Content.tsx`
- Modify: `webapp/src/app/page.tsx`
- Modify: `webapp/src/app/step/[id]/StepPageClient.tsx`

- [ ] **Step 1: Rewrite Step3Content with tabs and state awareness**

Replace `webapp/src/components/Step3Content.tsx` entirely. The new version:
- Accepts a `state` prop (default "MA")
- Has two tabs: "Facilities" and "Providers"
- Facilities tab loads from Supabase filtered by state (with static JSON fallback)
- Providers tab renders the new ProviderList component
- Tab styling uses existing CSS patterns

Key structure:
```tsx
"use client";
import { useState, useEffect } from "react";
import { supabase } from "@/lib/supabase";
import ScoreBreakdown from "./ScoreBreakdown";
import ProviderList from "./ProviderList";
// ... explanation section stays the same
// ... add tab toggle: Facilities | Providers
// ... Facilities tab: same as current but loads from Supabase with state filter
// ... Providers tab: <ProviderList state={state} />
```

Tab CSS (add to globals.css):
```css
.tab-row {
  display: flex;
  gap: 0;
  border-bottom: 1px solid var(--border);
  margin-bottom: 1rem;
}

.tab-btn {
  padding: 0.6rem 1.2rem;
  font-size: 0.82rem;
  font-weight: 600;
  color: var(--muted);
  background: none;
  border: none;
  border-bottom: 2px solid transparent;
  cursor: pointer;
  transition: color 0.2s, border-color 0.2s;
}

.tab-btn:hover { color: var(--text); }

.tab-btn.active {
  color: var(--accent);
  border-bottom-color: var(--accent);
}
```

- [ ] **Step 2: Add StateSelector to page header**

Update `webapp/src/app/page.tsx` — add StateSelector to the header. Since the home page is a server component, the state selection needs to be handled via URL params or a client wrapper. Simplest approach: wrap the header section in a client component.

Alternative (simpler): Add StateSelector only to the step pages (StepPageClient.tsx) where it's already a client component. The home page stays static. The state selector appears in the step page header next to "Massachusetts OB/GYN" badge.

Update `webapp/src/app/step/[id]/StepPageClient.tsx`:
- Add `const [selectedState, setSelectedState] = useState("MA");`
- Render StateSelector in the header
- Pass `selectedState` to Step3Content

- [ ] **Step 3: Build and verify**

Run: `cd webapp && npm run build`

- [ ] **Step 4: Commit**

```bash
git add webapp/src/components/Step3Content.tsx webapp/src/app/page.tsx webapp/src/app/step/[id]/StepPageClient.tsx webapp/src/app/globals.css
git commit -m "feat: state selector, Facilities/Providers tabs in Step 3"
```

---

## Task 4: Coverage Dashboard Page

**Files:**
- Create: `webapp/src/app/coverage/page.tsx`
- Modify: `webapp/src/app/page.tsx` (add link to coverage page)

- [ ] **Step 1: Create coverage page**

```tsx
// webapp/src/app/coverage/page.tsx
"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { supabase } from "@/lib/supabase";
import type { StateAdapter } from "@/lib/types";

const STATUS_COLORS: Record<string, { bg: string; text: string }> = {
  active: { bg: "rgba(74, 222, 128, 0.12)", text: "var(--green)" },
  national_only: { bg: "rgba(251, 191, 36, 0.12)", text: "var(--yellow)" },
  planned: { bg: "rgba(148, 163, 184, 0.1)", text: "var(--muted)" },
};

export default function CoveragePage() {
  const [states, setStates] = useState<StateAdapter[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function load() {
      const { data } = await supabase
        .from("state_adapters")
        .select("*")
        .order("state_name");
      if (data) setStates(data);
      setLoading(false);
    }
    load();
  }, []);

  const active = states.filter((s) => s.adapter_status === "active");
  const national = states.filter((s) => s.adapter_status === "national_only");
  const planned = states.filter((s) => s.adapter_status === "planned");
  const totalFacilities = states.reduce((sum, s) => sum + s.facility_count, 0);
  const totalProviders = states.reduce((sum, s) => sum + s.provider_count, 0);

  return (
    <main className="page-container">
      <div style={{ marginBottom: "1.5rem" }}>
        <Link href="/" style={{ display: "inline-flex", alignItems: "center", gap: "0.35rem",
          fontSize: "0.82rem", color: "var(--muted)", textDecoration: "none" }}>
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
            <polyline points="15 18 9 12 15 6" />
          </svg>
          Back to overview
        </Link>
      </div>

      <div className="page-header" style={{ marginBottom: "2rem" }}>
        <div className="region-badge">National Rollout</div>
        <h1 className="gradient-text">State Coverage Dashboard</h1>
        <p>Track which states have active scoring adapters and data coverage.</p>
      </div>

      {/* Summary stats */}
      <div className="stat-grid col-4" style={{ marginBottom: "2rem" }}>
        <div className="stat-box">
          <div className="stat-value" style={{ color: "var(--green)" }}>{active.length}</div>
          <div className="stat-label">Active States</div>
        </div>
        <div className="stat-box">
          <div className="stat-value" style={{ color: "var(--yellow)" }}>{national.length}</div>
          <div className="stat-label">Baseline Only</div>
        </div>
        <div className="stat-box">
          <div className="stat-value">{totalFacilities}</div>
          <div className="stat-label">Total Facilities</div>
        </div>
        <div className="stat-box">
          <div className="stat-value">{totalProviders}</div>
          <div className="stat-label">Total Providers</div>
        </div>
      </div>

      {loading ? (
        <div style={{ color: "var(--muted)" }}>Loading state data...</div>
      ) : states.length === 0 ? (
        <div className="explain-section">
          <p>No states configured yet. Run <code>python cli.py add-state TX</code> to add a state.</p>
        </div>
      ) : (
        <div className="data-table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>State</th>
                <th>Status</th>
                <th className="right">Facilities</th>
                <th className="right">Providers</th>
                <th>Last Run</th>
              </tr>
            </thead>
            <tbody>
              {states.map((s) => {
                const colors = STATUS_COLORS[s.adapter_status] ?? STATUS_COLORS.planned;
                return (
                  <tr key={s.state_code}>
                    <td>
                      <strong>{s.state_name}</strong>
                      <span style={{ color: "var(--muted)", marginLeft: "0.4rem", fontSize: "0.75rem" }}>{s.state_code}</span>
                    </td>
                    <td>
                      <span style={{ background: colors.bg, color: colors.text, padding: "0.2rem 0.55rem",
                        borderRadius: "6px", fontSize: "0.72rem", fontWeight: 600 }}>
                        {s.adapter_status.replace("_", " ")}
                      </span>
                    </td>
                    <td className="right">{s.facility_count}</td>
                    <td className="right">{s.provider_count}</td>
                    <td className="muted" style={{ fontSize: "0.78rem" }}>
                      {s.last_run_at ? new Date(s.last_run_at).toLocaleDateString() : "—"}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}

      <p className="page-footer" style={{ marginTop: "2rem" }}>
        Add states with <code>python cli.py add-state STATE_CODE</code> ·
        Run scoring with <code>python cli.py run --state STATE_CODE</code>
      </p>
    </main>
  );
}
```

- [ ] **Step 2: Add link to coverage page from home page**

Add a link after the domain grid in `webapp/src/app/page.tsx`:
```tsx
<div style={{ textAlign: "center", marginTop: "1.5rem" }}>
  <Link href="/coverage" style={{ color: "var(--accent)", fontSize: "0.88rem", textDecoration: "none" }}>
    View State Coverage Dashboard →
  </Link>
</div>
```

- [ ] **Step 3: Build and verify**

Run: `cd webapp && npm run build`

- [ ] **Step 4: Test locally**

Run: `cd webapp && npm run dev`
- Open http://localhost:3000 — see coverage link
- Open http://localhost:3000/coverage — see MA as active state
- Open http://localhost:3000/step/3 — see state selector and Facilities/Providers tabs

- [ ] **Step 5: Deploy**

```bash
cd Quality_ACOG
git add webapp/
git commit -m "feat: coverage dashboard and provider view for national expansion"
cd webapp && vercel --yes --prod --scope meroka
vercel alias set <deployment-url> quality-acog.vercel.app --scope meroka
```
