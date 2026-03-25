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
      {/* Explanation section */}
      <div className="explain-section">
        <h2>Step 2: Standardize and Map the Data</h2>
        <p>
          Each data source uses different formats, naming conventions, and identifiers. Before we
          can score anything, we need to normalize all of it into a single consistent structure.
          This is the transformation step.
        </p>

        <p>The transformation involves three operations:</p>

        <div className="explain-highlight">
          <strong>1. Entity resolution — link data to the correct facility</strong> — Each
          hospital has a unique CMS Certification Number (CCN). We use CCNs and address matching
          to ensure that data from different sources is attributed to the correct facility, even
          when sources use different naming conventions (e.g., &ldquo;BWH&rdquo; vs. &ldquo;Brigham
          and Women&rsquo;s Hospital&rdquo;).
        </div>

        <div className="explain-highlight">
          <strong>2. Guideline mapping — connect each metric to an ACOG standard</strong> — Each
          data point is mapped to the specific ACOG guideline it measures. For example, the
          &ldquo;primary cesarean rate&rdquo; from the DPH birth report maps to ACOG Obstetric
          Care Consensus #1, which sets the benchmark for NTSV (nulliparous, term, singleton,
          vertex) cesarean delivery rates.
        </div>

        <div className="explain-highlight">
          <strong>3. Evidence tier classification — rate the reliability of each data point</strong> — Not all data is equally reliable. We classify each metric into a confidence tier:
          <div style={{ marginTop: "0.6rem", display: "flex", flexDirection: "column", gap: "0.35rem" }}>
            <div style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
              <span className="tier-badge T1">T1</span>
              <span><strong>Tier 1 — Direct measurement</strong> from an audited source (e.g., DPH birth certificate data)</span>
            </div>
            <div style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
              <span className="tier-badge T2">T2</span>
              <span><strong>Tier 2 — Proxy measure</strong> that approximates the guideline (e.g., state-level data applied to facilities)</span>
            </div>
            <div style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
              <span className="tier-badge T3">T3</span>
              <span><strong>Tier 3 — Self-reported attestation</strong> from the facility (unverified)</span>
            </div>
          </div>
        </div>
      </div>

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
          <div className="stat-label">Subjects</div>
        </div>
      </div>

      {/* Tier breakdown */}
      <div className="inner-card" style={{ marginBottom: "1.25rem" }}>
        <p className="section-title">Trustworthiness Breakdown</p>
        <div style={{ display: "flex", gap: "1.5rem", alignItems: "center" }}>
          {Object.entries(tierCounts)
            .sort(([a], [b]) => a.localeCompare(b))
            .map(([tier, count]) => (
              <div key={tier} style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
                <span className={`tier-badge ${tier}`}>{tier}</span>
                <span style={{ fontWeight: 700, fontSize: "1rem", color: "var(--text)" }}>{count}</span>
                <span style={{ fontSize: "0.75rem", color: "var(--muted)" }}>facts</span>
              </div>
            ))}
        </div>
        <p style={{ fontSize: "0.75rem", color: "var(--muted)", marginTop: "0.6rem", marginBottom: 0 }}>
          T1 = directly measured · T2 = estimated · T3 = self-reported by the hospital
        </p>
      </div>

      {/* Metric records table */}
      <p className="section-title">Organized Facts (Metric Records)</p>
      <MetricTable records={records} />
    </div>
  );
}
