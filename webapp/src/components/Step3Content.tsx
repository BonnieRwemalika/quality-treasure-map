"use client";

import { useEffect, useState } from "react";
import ScoreBreakdown from "./ScoreBreakdown";
import ProviderList from "./ProviderList";
import step3Data from "@/data/step3-scores.json";
import { EntityScore } from "@/lib/types";
import { supabase } from "@/lib/supabase";

interface Props {
  state?: string;
}

function scoreColor(score: number | null): string {
  if (score === null) return "var(--muted)";
  if (score >= 80) return "var(--green)";
  if (score >= 60) return "var(--yellow)";
  return "var(--red)";
}

function FacilitiesTab({ state }: { state: string }) {
  const [facilities, setFacilities] = useState<EntityScore[]>([]);
  const [selectedId, setSelectedId] = useState<string>("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function load() {
      setLoading(true);
      try {
        const { data, error } = await supabase
          .from("guideline_scores")
          .select("*")
          .eq("entity_type", "facility")
          .eq("state", state);

        if (!error && data && data.length > 0) {
          // Group into EntityScore objects keyed by entity_id
          const map: Record<string, EntityScore> = {};
          for (const row of data) {
            if (!map[row.entity_id]) {
              map[row.entity_id] = {
                entity_id: row.entity_id,
                entity_type: row.entity_type,
                entity_name: row.entity_name,
                composite_score: row.composite_score ?? null,
                domain_scores: {},
                coverage_pct: row.coverage_pct ?? null,
                score_basis: row.score_basis ?? "",
                scored_at: row.scored_at ?? new Date().toISOString(),
              };
            }
            if (row.domain && row.domain_score != null) {
              map[row.entity_id].domain_scores[row.domain] = {
                score: row.domain_score,
                coverage_pct: row.domain_coverage_pct ?? 0,
                guideline_count: row.guideline_count ?? 0,
                t1: row.t1 ?? 0,
                t2: row.t2 ?? 0,
                t3: row.t3 ?? 0,
              };
            }
          }
          const list = Object.values(map);
          setFacilities(list);
          if (list.length > 0) setSelectedId(list[0].entity_id);
        } else {
          // Fall back to static JSON (filter to state if possible)
          const staticData = step3Data as EntityScore[];
          setFacilities(staticData);
          if (staticData.length > 0) setSelectedId(staticData[0].entity_id);
        }
      } catch {
        const staticData = step3Data as EntityScore[];
        setFacilities(staticData);
        if (staticData.length > 0) setSelectedId(staticData[0].entity_id);
      }
      setLoading(false);
    }
    load();
  }, [state]);

  if (loading) {
    return <p style={{ fontSize: "0.88rem", color: "var(--muted)", padding: "1rem 0" }}>Loading facilities…</p>;
  }

  const selected = facilities.find((f) => f.entity_id === selectedId) ?? facilities[0];
  const highestScore = facilities.length > 0 ? Math.max(...facilities.map((f) => f.composite_score ?? 0)) : 0;
  const avgScore =
    facilities.length > 0
      ? facilities.reduce((sum, f) => sum + (f.composite_score ?? 0), 0) / facilities.length
      : 0;

  return (
    <>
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
    </>
  );
}

export default function Step3Content({ state = "MA" }: Props) {
  const [activeTab, setActiveTab] = useState<"facilities" | "providers">("facilities");

  return (
    <div>
      {/* Explanation section */}
      <div className="explain-section">
        <h2>Step 3: Score Against ACOG Benchmarks</h2>
        <p>
          Each metric is compared to the ACOG-defined benchmark for that guideline. The result is
          a score from 0 to 100, where 100 means the facility fully meets or exceeds the standard.
        </p>

        <div className="explain-example">
          <strong>Scoring example — NTSV Cesarean Rate:</strong>
          <p style={{ marginTop: "0.5rem", marginBottom: "0.4rem" }}>
            ACOG Obstetric Care Consensus #1 recommends an NTSV cesarean rate of 23.9% or lower.
            The scoring formula compares each facility&rsquo;s actual rate to this target:
          </p>
          <div style={{ display: "flex", flexDirection: "column", gap: "0.3rem" }}>
            <div>
              <strong>Facility A:</strong> 20.0% cesarean rate &rarr; at or below 23.9% target
              &rarr; <span style={{ color: "var(--green)", fontWeight: 700 }}>Score: 100/100</span>
            </div>
            <div>
              <strong>Facility B:</strong> 32.0% cesarean rate &rarr; above target, linear decay toward
              40% worst case &rarr; <span style={{ color: "var(--yellow)", fontWeight: 700 }}>Score: 50/100</span>
            </div>
          </div>
        </div>

        <p style={{ marginTop: "1rem" }}>
          <strong>Evidence tier weighting:</strong> Scores are adjusted based on data reliability.
        </p>
        <div style={{ display: "flex", flexDirection: "column", gap: "0.3rem", marginBottom: "0.8rem" }}>
          <div style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
            <span className="tier-badge T1">T1</span>
            <span>Direct measurement — counts at <strong>full weight</strong> (1.0x)</span>
          </div>
          <div style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
            <span className="tier-badge T2">T2</span>
            <span>Proxy measure — counts at <strong>75% weight</strong> (0.75x)</span>
          </div>
          <div style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
            <span className="tier-badge T3">T3</span>
            <span>Self-reported — counts at <strong>50% weight</strong> (0.5x)</span>
          </div>
        </div>

        <div className="explain-highlight">
          <strong>Composite score calculation:</strong>
          <p style={{ marginTop: "0.4rem", marginBottom: "0.4rem" }}>
            Individual guideline scores are grouped into 6 clinical domains. Each domain score is
            a weighted average of its guideline scores. The composite score is then calculated
            using these domain weights:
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
          <strong>Minimum data threshold:</strong> A facility must have scored data in at least
          3 of the 6 domains to receive a composite score. If insufficient data is available, the
          facility is marked as &ldquo;insufficient data&rdquo; rather than producing a misleading score.
        </div>
      </div>

      {/* Tab row */}
      <div className="tab-row">
        <button
          className={`tab-btn ${activeTab === "facilities" ? "active" : ""}`}
          onClick={() => setActiveTab("facilities")}
        >
          Facilities
        </button>
        <button
          className={`tab-btn ${activeTab === "providers" ? "active" : ""}`}
          onClick={() => setActiveTab("providers")}
        >
          Providers
        </button>
      </div>

      {/* Tab content */}
      {activeTab === "facilities" ? (
        <FacilitiesTab state={state} />
      ) : (
        <ProviderList state={state} />
      )}
    </div>
  );
}
