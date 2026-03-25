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
      {/* Summary stats */}
      <div className="stat-grid" style={{ marginBottom: "1.5rem" }}>
        <div className="stat-box">
          <div className="stat-value" style={{ color: "var(--green)" }}>{facilities.length}</div>
          <div className="stat-label">Facilities Scored</div>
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
          <p className="section-title">Facilities</p>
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
