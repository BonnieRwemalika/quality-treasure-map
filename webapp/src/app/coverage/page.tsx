"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { supabase } from "@/lib/supabase";
import { StateAdapter } from "@/lib/types";

const FALLBACK: StateAdapter[] = [
  {
    state_code: "MA",
    state_name: "Massachusetts",
    adapter_status: "active",
    sources_available: ["leapfrog", "cms_care_compare", "cdc_wonder", "nppes", "masshealth"],
    facility_count: 10,
    provider_count: 0,
    last_run_at: null,
  },
];

function statusColor(status: StateAdapter["adapter_status"]): string {
  if (status === "active") return "var(--green)";
  if (status === "national_only") return "var(--yellow)";
  return "var(--muted)";
}

function statusLabel(status: StateAdapter["adapter_status"]): string {
  if (status === "active") return "Active";
  if (status === "national_only") return "Baseline Only";
  return "Planned";
}

function StatusBadge({ status }: { status: StateAdapter["adapter_status"] }) {
  const color = statusColor(status);
  return (
    <span
      style={{
        display: "inline-block",
        fontSize: "0.72rem",
        fontWeight: 600,
        padding: "0.2rem 0.55rem",
        borderRadius: "6px",
        background: `${color}18`,
        color,
        border: `1px solid ${color}40`,
      }}
    >
      {statusLabel(status)}
    </span>
  );
}

function formatDate(iso: string | null): string {
  if (!iso) return "—";
  return new Date(iso).toLocaleDateString();
}

export default function CoveragePage() {
  const [states, setStates] = useState<StateAdapter[]>(FALLBACK);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function load() {
      setLoading(true);
      try {
        const { data, error } = await supabase
          .from("state_adapters")
          .select("*")
          .order("state_name");
        if (!error && data && data.length > 0) {
          setStates(data as StateAdapter[]);
        }
      } catch {
        // use fallback
      }
      setLoading(false);
    }
    load();
  }, []);

  const activeCount = states.filter((s) => s.adapter_status === "active").length;
  const baselineCount = states.filter((s) => s.adapter_status === "national_only").length;
  const totalFacilities = states.reduce((sum, s) => sum + (s.facility_count ?? 0), 0);
  const totalProviders = states.reduce((sum, s) => sum + (s.provider_count ?? 0), 0);

  return (
    <main className="page-container">
      {/* Back link */}
      <div style={{ marginBottom: "1.5rem" }}>
        <Link
          href="/"
          style={{
            display: "inline-flex", alignItems: "center", gap: "0.35rem",
            fontSize: "0.82rem", color: "var(--muted)", textDecoration: "none",
          }}
        >
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
            <polyline points="15 18 9 12 15 6" />
          </svg>
          Back to overview
        </Link>
      </div>

      {/* Header */}
      <div className="page-header" style={{ marginBottom: "2rem" }}>
        <div className="region-badge">National Expansion</div>
        <h1 className="gradient-text">State Coverage Dashboard</h1>
        <p>Current data adapter status and coverage counts across all tracked states.</p>
      </div>

      {/* Summary stats */}
      <div className="stat-grid col-4" style={{ marginBottom: "2rem" }}>
        <div className="stat-box">
          <div className="stat-value" style={{ color: "var(--green)" }}>{activeCount}</div>
          <div className="stat-label">Active States</div>
        </div>
        <div className="stat-box">
          <div className="stat-value" style={{ color: "var(--yellow)" }}>{baselineCount}</div>
          <div className="stat-label">Baseline Only</div>
        </div>
        <div className="stat-box">
          <div className="stat-value" style={{ color: "var(--accent)" }}>{totalFacilities.toLocaleString()}</div>
          <div className="stat-label">Total Facilities</div>
        </div>
        <div className="stat-box">
          <div className="stat-value" style={{ color: "var(--purple)" }}>{totalProviders.toLocaleString()}</div>
          <div className="stat-label">Total Providers</div>
        </div>
      </div>

      {/* Table */}
      {loading ? (
        <p style={{ color: "var(--muted)", fontSize: "0.88rem" }}>Loading state coverage data…</p>
      ) : (
        <div className="data-table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>State</th>
                <th>Code</th>
                <th>Status</th>
                <th className="right">Facilities</th>
                <th className="right">Providers</th>
                <th>Last Run</th>
                <th>Sources</th>
              </tr>
            </thead>
            <tbody>
              {states.map((s) => (
                <tr key={s.state_code}>
                  <td style={{ fontWeight: 500 }}>{s.state_name}</td>
                  <td className="mono">{s.state_code}</td>
                  <td>
                    <StatusBadge status={s.adapter_status} />
                  </td>
                  <td className="right">{s.facility_count?.toLocaleString() ?? "—"}</td>
                  <td className="right">{s.provider_count?.toLocaleString() ?? "—"}</td>
                  <td className="muted">{formatDate(s.last_run_at)}</td>
                  <td className="muted">
                    {s.sources_available && s.sources_available.length > 0
                      ? s.sources_available.join(", ")
                      : "—"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      <p className="page-footer" style={{ marginTop: "2rem" }}>
        Coverage data reflects last pipeline run · Active = full state adapter · Baseline Only = national CMS data
      </p>
    </main>
  );
}
