"use client";

import { EntityScore, DomainScore } from "@/lib/types";

interface ScoreBreakdownProps {
  facility: EntityScore;
}

const DOMAIN_LABELS: Record<string, string> = {
  labor_delivery: "Labor & Delivery",
  prenatal: "Prenatal Care",
  maternal_safety: "Maternal Safety",
  postpartum: "Postpartum",
  gynecologic: "Gynecologic",
  equity_mental_health: "Equity & Mental Health",
};

const DOMAIN_WEIGHTS: Record<string, number> = {
  labor_delivery: 0.25,
  prenatal: 0.2,
  maternal_safety: 0.2,
  postpartum: 0.15,
  gynecologic: 0.1,
  equity_mental_health: 0.1,
};

function getScoreClass(score: number): "green" | "yellow" | "red" {
  if (score >= 80) return "green";
  if (score >= 60) return "yellow";
  return "red";
}

function ScoreBar({ value }: { value: number }) {
  const pct = Math.min(100, Math.max(0, value));
  const cls = getScoreClass(value);

  return (
    <div className="score-bar-wrap">
      <div className="score-bar-track">
        <div
          className={`score-bar-fill ${cls}`}
          style={{ width: `${pct}%` }}
        />
      </div>
      <span className="score-bar-value">{value.toFixed(1)}</span>
    </div>
  );
}

function TierPip({ tier, count }: { tier: string; count: number }) {
  if (count === 0) return null;
  return (
    <span className={`tier-badge ${tier}`}>
      {tier} <span style={{ opacity: 0.7 }}>×{count}</span>
    </span>
  );
}

function DomainRow({ domainKey, domain }: { domainKey: string; domain: DomainScore }) {
  const label = DOMAIN_LABELS[domainKey] ?? domainKey;
  const weight = DOMAIN_WEIGHTS[domainKey];

  return (
    <div className="domain-row-card">
      <div
        style={{
          display: "flex",
          alignItems: "flex-start",
          justifyContent: "space-between",
          gap: "1rem",
          marginBottom: "0.6rem",
        }}
      >
        <div>
          <p style={{ margin: 0, fontWeight: 600, fontSize: "0.88rem", color: "var(--text)" }}>
            {label}
          </p>
          <p style={{ margin: "0.15rem 0 0", fontSize: "0.72rem", color: "var(--muted)" }}>
            {domain.guideline_count} guidelines
            {weight !== undefined && ` · weight ${(weight * 100).toFixed(0)}%`}
            {` · coverage ${domain.coverage_pct.toFixed(0)}%`}
          </p>
        </div>
        <div style={{ display: "flex", gap: "0.35rem", flexShrink: 0, flexWrap: "wrap", justifyContent: "flex-end" }}>
          <TierPip tier="T1" count={domain.t1} />
          <TierPip tier="T2" count={domain.t2} />
          <TierPip tier="T3" count={domain.t3} />
        </div>
      </div>
      <ScoreBar value={domain.score} />
    </div>
  );
}

export default function ScoreBreakdown({ facility }: ScoreBreakdownProps) {
  const compositeScore = facility.composite_score ?? 0;
  const cls = getScoreClass(compositeScore);
  const domainEntries = Object.entries(facility.domain_scores);

  return (
    <div>
      {/* Composite header */}
      <div className="composite-header">
        <div
          style={{
            display: "flex",
            alignItems: "flex-start",
            justifyContent: "space-between",
            gap: "1rem",
          }}
        >
          <div style={{ flex: 1, minWidth: 0 }}>
            <h3 style={{ margin: 0, fontSize: "1rem", fontWeight: 700, color: "var(--text)" }}>
              {facility.entity_name}
            </h3>
            <p style={{ margin: "0.25rem 0 0", fontSize: "0.72rem", color: "var(--muted)" }}>
              {facility.entity_type} · ID {facility.entity_id} · Scored{" "}
              {facility.scored_at ? new Date(facility.scored_at).toLocaleDateString() : "—"}
            </p>
            <div
              style={{
                display: "flex",
                gap: "1rem",
                marginTop: "0.5rem",
              }}
            >
              <span style={{ fontSize: "0.78rem", color: "var(--muted)" }}>
                Coverage:{" "}
                <span style={{ color: "var(--text)", fontWeight: 600 }}>
                  {facility.coverage_pct?.toFixed(0) ?? "—"}%
                </span>
              </span>
              <span style={{ fontSize: "0.78rem", color: "var(--muted)" }}>
                Basis:{" "}
                <span style={{ color: "var(--text)", fontWeight: 600 }}>
                  {facility.score_basis}
                </span>
              </span>
            </div>
          </div>
          <div style={{ textAlign: "right", flexShrink: 0 }}>
            <div className={`composite-score-number ${cls}`}>
              {compositeScore.toFixed(1)}
            </div>
            <div style={{ fontSize: "0.68rem", color: "var(--muted)", marginTop: "0.15rem" }}>
              composite score
            </div>
          </div>
        </div>
        <div style={{ marginTop: "1rem" }}>
          <ScoreBar value={compositeScore} />
        </div>
      </div>

      {/* Domain breakdown */}
      {domainEntries.length > 0 && (
        <div>
          <p className="section-title">Domain Scores</p>
          {domainEntries.map(([key, domain]) => (
            <DomainRow key={key} domainKey={key} domain={domain} />
          ))}
        </div>
      )}
    </div>
  );
}
