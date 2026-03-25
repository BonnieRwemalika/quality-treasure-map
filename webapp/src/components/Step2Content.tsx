"use client";

import MetricTable from "./MetricTable";
import step2Data from "@/data/step2-transform.json";
import { MetricRecord } from "@/lib/types";

interface Step2Data {
  metric_records: MetricRecord[];
  entity_summary: {
    facility_count: number;
    provider_count: number;
  };
}

export default function Step2Content() {
  const data = step2Data as Step2Data;
  const records = data.metric_records;
  const summary = data.entity_summary;

  const tierCounts = records.reduce<Record<string, number>>((acc, r) => {
    acc[r.data_tier] = (acc[r.data_tier] ?? 0) + 1;
    return acc;
  }, {});

  const domainCounts = records.reduce<Record<string, number>>((acc, r) => {
    acc[r.domain] = (acc[r.domain] ?? 0) + 1;
    return acc;
  }, {});

  return (
    <div>
      {/* Summary stats */}
      <div className="stat-grid col-4" style={{ marginBottom: "1.5rem" }}>
        <div className="stat-box">
          <div className="stat-value" style={{ color: "var(--purple)" }}>{records.length}</div>
          <div className="stat-label">Metric Records</div>
        </div>
        <div className="stat-box">
          <div className="stat-value">{summary.facility_count}</div>
          <div className="stat-label">Facilities</div>
        </div>
        <div className="stat-box">
          <div className="stat-value">{summary.provider_count}</div>
          <div className="stat-label">Providers</div>
        </div>
        <div className="stat-box">
          <div className="stat-value">{Object.keys(domainCounts).length}</div>
          <div className="stat-label">Clinical Domains</div>
        </div>
      </div>

      {/* Tier breakdown */}
      <div className="inner-card" style={{ marginBottom: "1.25rem" }}>
        <p className="section-title">Evidence Tier Breakdown</p>
        <div style={{ display: "flex", gap: "1.5rem", alignItems: "center" }}>
          {Object.entries(tierCounts)
            .sort(([a], [b]) => a.localeCompare(b))
            .map(([tier, count]) => (
              <div key={tier} style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
                <span className={`tier-badge ${tier}`}>{tier}</span>
                <span style={{ fontWeight: 700, fontSize: "1rem", color: "var(--text)" }}>{count}</span>
                <span style={{ fontSize: "0.75rem", color: "var(--muted)" }}>records</span>
              </div>
            ))}
        </div>
        <p style={{ fontSize: "0.75rem", color: "var(--muted)", marginTop: "0.6rem", marginBottom: 0 }}>
          T1 = direct clinical measure · T2 = proxy measure · T3 = state-level aggregate
        </p>
      </div>

      {/* Metric records table */}
      <p className="section-title">Normalized Metric Records</p>
      <MetricTable records={records} />
    </div>
  );
}
