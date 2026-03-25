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
        <h2>Step 2: Organize the Facts</h2>
        <p>
          Different sources call things by different names and organize data differently. It is
          like getting report cards from different schools — one might say &ldquo;A, B, C&rdquo;
          and another might say &ldquo;90%, 80%, 70%.&rdquo; We need to put everything into
          one standard format before we can compare.
        </p>

        <p>We need to do three things:</p>

        <div className="explain-highlight">
          <strong>1. Match each fact to the right hospital</strong> — We use hospital ID numbers
          and addresses to connect the dots. Every hospital in America has a unique ID number
          (called a CMS ID), so we can be sure we are talking about the same hospital even when
          different sources name it differently.
        </div>

        <div className="explain-highlight">
          <strong>2. Match each fact to the right ACOG rule</strong> — For example, the
          &ldquo;primary cesarean rate&rdquo; from the birth report matches ACOG&rsquo;s rule
          about keeping C-sections (cesarean sections) low. We give each fact a guideline ID so
          we know which rule it is evidence for.
        </div>

        <div className="explain-highlight">
          <strong>3. Label how trustworthy each fact is</strong> — Not all facts are equally
          reliable. We use a 3-level system:
          <div style={{ marginTop: "0.6rem", display: "flex", flexDirection: "column", gap: "0.35rem" }}>
            <div style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
              <span className="tier-badge T1">T1</span>
              <span><strong>Tier 1</strong> — Measured directly (like a test score from the teacher)</span>
            </div>
            <div style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
              <span className="tier-badge T2">T2</span>
              <span><strong>Tier 2</strong> — A close estimate (like guessing a test score from homework grades)</span>
            </div>
            <div style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
              <span className="tier-badge T3">T3</span>
              <span><strong>Tier 3</strong> — The hospital told us themselves (like a student grading their own test)</span>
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
