"use client";

import { useEffect, useState } from "react";
import { supabase } from "@/lib/supabase";
import { Provider } from "@/lib/types";
import ProviderDetail from "./ProviderDetail";

interface Props {
  state: string;
}

function scoreColor(score: number | null): string {
  if (score === null) return "var(--muted)";
  if (score >= 80) return "var(--green)";
  if (score >= 60) return "var(--yellow)";
  return "var(--red)";
}

export default function ProviderList({ state }: Props) {
  const [providers, setProviders] = useState<Provider[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [selectedNpi, setSelectedNpi] = useState<string | null>(null);

  useEffect(() => {
    async function load() {
      setLoading(true);
      setSelectedNpi(null);
      try {
        const { data, error } = await supabase
          .from("providers")
          .select("*")
          .eq("state", state)
          .order("composite_score", { ascending: false });
        if (!error && data) {
          setProviders(data as Provider[]);
          if (data.length > 0) setSelectedNpi(data[0].npi);
        } else {
          setProviders([]);
        }
      } catch {
        setProviders([]);
      }
      setLoading(false);
    }
    load();
  }, [state]);

  const filtered = providers.filter(
    (p) =>
      p.name.toLowerCase().includes(search.toLowerCase()) ||
      p.npi.includes(search) ||
      p.specialty.toLowerCase().includes(search.toLowerCase())
  );

  const selectedProvider = providers.find((p) => p.npi === selectedNpi) ?? null;

  if (loading) {
    return (
      <p style={{ fontSize: "0.88rem", color: "var(--muted)", padding: "1rem 0" }}>
        Loading providers…
      </p>
    );
  }

  if (providers.length === 0) {
    return (
      <p style={{ fontSize: "0.88rem", color: "var(--muted)", padding: "1rem 0" }}>
        No provider data available for {state} yet.
      </p>
    );
  }

  return (
    <div style={{ display: "flex", gap: "1.25rem", alignItems: "flex-start" }}>
      {/* Left: searchable list */}
      <div style={{ width: "240px", flexShrink: 0 }}>
        <div className="filter-row" style={{ marginBottom: "0.6rem" }}>
          <input
            className="filter-input"
            placeholder="Search name, NPI, specialty…"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            style={{ minWidth: 0, width: "100%" }}
          />
        </div>
        <p className="section-title">{filtered.length} Providers</p>
        <div className="facility-list">
          {filtered.map((p) => (
            <button
              key={p.npi}
              className={`facility-btn ${selectedNpi === p.npi ? "active" : ""}`}
              onClick={() => setSelectedNpi(p.npi)}
            >
              <div className="facility-btn-name">{p.name}</div>
              <div style={{ fontSize: "0.7rem", color: "var(--muted)", marginTop: "0.05rem" }}>
                NPI {p.npi} · {p.specialty}
              </div>
              <div
                className="facility-btn-score"
                style={{ color: scoreColor(p.composite_score) }}
              >
                {p.composite_score?.toFixed(1) ?? "—"}
              </div>
            </button>
          ))}
        </div>
      </div>

      {/* Right: detail panel */}
      <div style={{ flex: 1, minWidth: 0 }}>
        {selectedProvider ? (
          <ProviderDetail provider={selectedProvider} />
        ) : (
          <p style={{ fontSize: "0.88rem", color: "var(--muted)" }}>
            Select a provider to view details.
          </p>
        )}
      </div>
    </div>
  );
}
