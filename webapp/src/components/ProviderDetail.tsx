"use client";

import { useEffect, useState } from "react";
import { supabase } from "@/lib/supabase";
import { Provider, EntityScore } from "@/lib/types";
import ScoreBreakdown from "./ScoreBreakdown";

interface AffiliationRow {
  facility_ccn: string;
  affiliation_weight: number;
  source: string;
  confidence: number;
  facility_name?: string;
}

interface Props {
  provider: Provider;
}

function scoreColor(score: number | null): string {
  if (score === null) return "var(--muted)";
  if (score >= 80) return "var(--green)";
  if (score >= 60) return "var(--yellow)";
  return "var(--red)";
}

function providerToEntityScore(p: Provider): EntityScore {
  return {
    entity_id: p.npi,
    entity_type: "provider",
    entity_name: p.name,
    composite_score: p.composite_score,
    domain_scores: p.domain_scores,
    coverage_pct: p.coverage_pct,
    score_basis: p.score_basis,
    scored_at: new Date().toISOString(),
  };
}

export default function ProviderDetail({ provider }: Props) {
  const [affiliations, setAffiliations] = useState<AffiliationRow[]>([]);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    async function load() {
      setLoading(true);
      try {
        const { data: affData, error: affError } = await supabase
          .from("provider_affiliations")
          .select("facility_ccn, affiliation_weight, source, confidence")
          .eq("provider_npi", provider.npi)
          .order("affiliation_weight", { ascending: false });

        if (affError || !affData) {
          setAffiliations([]);
          setLoading(false);
          return;
        }

        // Enrich with facility names
        const ccns = affData.map((a) => a.facility_ccn);
        if (ccns.length > 0) {
          const { data: facData } = await supabase
            .from("facilities")
            .select("ccn, name")
            .in("ccn", ccns);

          const nameMap: Record<string, string> = {};
          if (facData) {
            for (const f of facData) {
              nameMap[f.ccn] = f.name;
            }
          }

          setAffiliations(
            affData.map((a) => ({
              ...a,
              facility_name: nameMap[a.facility_ccn] ?? a.facility_ccn,
            }))
          );
        } else {
          setAffiliations([]);
        }
      } catch {
        setAffiliations([]);
      }
      setLoading(false);
    }
    load();
  }, [provider.npi]);

  const entityScore = providerToEntityScore(provider);

  return (
    <div>
      {/* Provider header card */}
      <div className="composite-header" style={{ marginBottom: "1rem" }}>
        <div style={{ display: "flex", alignItems: "flex-start", justifyContent: "space-between", gap: "1rem" }}>
          <div style={{ flex: 1, minWidth: 0 }}>
            <h3 style={{ margin: 0, fontSize: "1rem", fontWeight: 700, color: "var(--text)" }}>
              {provider.name}
            </h3>
            <p style={{ margin: "0.2rem 0 0", fontSize: "0.72rem", color: "var(--muted)" }}>
              NPI {provider.npi} · {provider.specialty} · {provider.state}
            </p>
            <p style={{ margin: "0.15rem 0 0", fontSize: "0.72rem", color: "var(--muted)" }}>
              Basis: <span style={{ color: "var(--text)", fontWeight: 600 }}>{provider.score_basis}</span>
              {provider.coverage_pct != null && (
                <> · Coverage: <span style={{ color: "var(--text)", fontWeight: 600 }}>{provider.coverage_pct.toFixed(0)}%</span></>
              )}
            </p>
          </div>
          <div style={{ textAlign: "right", flexShrink: 0 }}>
            <div
              className="composite-score-number"
              style={{ color: scoreColor(provider.composite_score) }}
            >
              {provider.composite_score?.toFixed(1) ?? "—"}
            </div>
            <div style={{ fontSize: "0.68rem", color: "var(--muted)", marginTop: "0.15rem" }}>
              composite score
            </div>
          </div>
        </div>
      </div>

      {/* Affiliated facilities */}
      <div style={{ marginBottom: "1rem" }}>
        <p className="section-title">Affiliated Facilities</p>
        {loading ? (
          <p style={{ fontSize: "0.82rem", color: "var(--muted)" }}>Loading affiliations…</p>
        ) : affiliations.length === 0 ? (
          <p style={{ fontSize: "0.82rem", color: "var(--muted)" }}>No affiliated facilities found.</p>
        ) : (
          <div className="data-table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Facility</th>
                  <th>CCN</th>
                  <th className="right">Weight</th>
                  <th className="right">Confidence</th>
                  <th>Source</th>
                </tr>
              </thead>
              <tbody>
                {affiliations.map((a) => (
                  <tr key={a.facility_ccn}>
                    <td>{a.facility_name ?? a.facility_ccn}</td>
                    <td className="mono">{a.facility_ccn}</td>
                    <td className="right">{(a.affiliation_weight * 100).toFixed(0)}%</td>
                    <td className="right">{(a.confidence * 100).toFixed(0)}%</td>
                    <td className="muted">{a.source}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Domain score breakdown */}
      {Object.keys(provider.domain_scores).length > 0 && (
        <div>
          <p className="section-title">Domain Score Breakdown</p>
          <ScoreBreakdown facility={entityScore} />
        </div>
      )}
    </div>
  );
}
