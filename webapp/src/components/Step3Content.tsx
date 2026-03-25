"use client";

import { useState } from "react";
import ScoreBreakdown from "./ScoreBreakdown";
import step3Data from "@/data/step3-scores.json";
import { EntityScore } from "@/lib/types";

function scoreColor(score: number | null): string {
  if (score === null) return "var(--muted)";
  if (score >= 80) return "var(--green)";
  if (score >= 60) return "var(--yellow)";
  return "var(--red)";
}

export default function Step3Content() {
  const facilities = step3Data as EntityScore[];
  const [selectedId, setSelectedId] = useState<string>(
    facilities[0]?.entity_id ?? ""
  );

  const selected = facilities.find((f) => f.entity_id === selectedId) ?? facilities[0];

  const highestScore = Math.max(...facilities.map((f) => f.composite_score ?? 0));
  const avgScore =
    facilities.reduce((sum, f) => sum + (f.composite_score ?? 0), 0) / facilities.length;

  return (
    <div>
      {/* Explanation section */}
      <div className="explain-section">
        <h2>Step 3: Give the Grades</h2>
        <p>
          Now we compare each hospital&rsquo;s numbers to what ACOG says they <strong>should</strong>{" "}
          be. It is like grading a test — every question has a right answer, and we check how
          close each hospital came.
        </p>

        <div className="explain-example">
          <strong>A real example of how grading works:</strong>
          <p style={{ marginTop: "0.5rem", marginBottom: "0.4rem" }}>
            ACOG says a hospital&rsquo;s C-section rate for first-time moms should be 23.9% or
            lower. Let&rsquo;s grade two hospitals:
          </p>
          <div style={{ display: "flex", flexDirection: "column", gap: "0.3rem" }}>
            <div>
              <strong>Hospital A:</strong> 20% C-section rate &rarr; That&rsquo;s below 23.9%
              &rarr; <span style={{ color: "var(--green)", fontWeight: 700 }}>Score: 100/100</span>
            </div>
            <div>
              <strong>Hospital B:</strong> 32% C-section rate &rarr; That&rsquo;s above 23.9%
              &rarr; <span style={{ color: "var(--yellow)", fontWeight: 700 }}>Score: 50/100</span>
            </div>
          </div>
        </div>

        <p style={{ marginTop: "1rem" }}>
          <strong>How we handle different types of facts:</strong>
        </p>
        <div style={{ display: "flex", flexDirection: "column", gap: "0.3rem", marginBottom: "0.8rem" }}>
          <div style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
            <span className="tier-badge T1">T1</span>
            <span>Tier 1 facts count <strong>fully</strong> (multiplied by 1.0)</span>
          </div>
          <div style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
            <span className="tier-badge T2">T2</span>
            <span>Tier 2 facts count <strong>75%</strong> (multiplied by 0.75) — because they are estimates</span>
          </div>
          <div style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
            <span className="tier-badge T3">T3</span>
            <span>Tier 3 facts count <strong>50%</strong> (multiplied by 0.5) — because the hospital graded itself</span>
          </div>
        </div>

        <div className="explain-highlight">
          <strong>How we combine everything into one final grade:</strong>
          <p style={{ marginTop: "0.4rem", marginBottom: "0.4rem" }}>
            We group facts into 6 subjects (like classes in school), grade each subject, then
            combine them into one final score with these weights:
          </p>
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "0.2rem 1.5rem" }}>
            <div>Labor &amp; Delivery: <strong>25%</strong></div>
            <div>Prenatal Care: <strong>20%</strong></div>
            <div>Maternal Safety: <strong>20%</strong></div>
            <div>Postpartum Care: <strong>15%</strong></div>
            <div>Gynecologic Care: <strong>10%</strong></div>
            <div>Equity &amp; Mental Health: <strong>10%</strong></div>
          </div>
        </div>

        <div className="explain-example" style={{ marginTop: "0.8rem" }}>
          <strong>Important rule:</strong> A hospital needs grades in at least 3 subjects to get
          a final score. If we do not have enough facts, we say &ldquo;not enough data&rdquo;
          instead of guessing.
        </div>
      </div>

      {/* Summary stats */}
      <div className="stat-grid" style={{ marginBottom: "1.5rem" }}>
        <div className="stat-box">
          <div className="stat-value" style={{ color: "var(--green)" }}>{facilities.length}</div>
          <div className="stat-label">Hospitals Graded</div>
        </div>
        <div className="stat-box">
          <div className="stat-value" style={{ color: "var(--green)" }}>
            {highestScore.toFixed(1)}
          </div>
          <div className="stat-label">Highest Score</div>
        </div>
        <div className="stat-box">
          <div className="stat-value" style={{ color: "var(--yellow)" }}>
            {avgScore.toFixed(1)}
          </div>
          <div className="stat-label">Average Score</div>
        </div>
      </div>

      <div style={{ display: "flex", gap: "1.25rem", alignItems: "flex-start" }}>
        {/* Facility list */}
        <div style={{ width: "220px", flexShrink: 0 }}>
          <p className="section-title">Hospitals</p>
          <div className="facility-list">
            {facilities.map((f) => (
              <button
                key={f.entity_id}
                className={`facility-btn ${selectedId === f.entity_id ? "active" : ""}`}
                onClick={() => setSelectedId(f.entity_id)}
              >
                <div className="facility-btn-name">{f.entity_name}</div>
                <div
                  className="facility-btn-score"
                  style={{ color: scoreColor(f.composite_score) }}
                >
                  {f.composite_score?.toFixed(1) ?? "—"}
                </div>
              </button>
            ))}
          </div>
        </div>

        {/* Score breakdown */}
        <div style={{ flex: 1, minWidth: 0 }}>
          {selected && <ScoreBreakdown facility={selected} />}
        </div>
      </div>
    </div>
  );
}
