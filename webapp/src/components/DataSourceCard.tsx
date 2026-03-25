"use client";

import { useState } from "react";
import DataPreview from "./DataPreview";
import { DataSource } from "@/lib/types";

interface DataSourceCardProps {
  source: DataSource;
}

const SOURCE_LABELS: Record<string, string> = {
  leapfrog: "Leapfrog Group Hospital Survey",
  cms_care_compare: "CMS Care Compare",
  cdc_wonder: "CDC WONDER",
  nppes: "NPPES NPI Registry",
};

export default function DataSourceCard({ source }: DataSourceCardProps) {
  const [expanded, setExpanded] = useState(false);
  const displayName = SOURCE_LABELS[source.name] ?? source.name;

  return (
    <div className="source-card">
      <div className="source-card-header">
        <div style={{ flex: 1, minWidth: 0 }}>
          <p className="source-card-title">{displayName}</p>
          <p className="source-card-meta">
            <span style={{ color: "var(--text)", fontWeight: 600 }}>{source.record_count}</span>{" "}
            records ·{" "}
            <span style={{ color: "var(--text)", fontWeight: 600 }}>{source.columns.length}</span>{" "}
            columns
          </p>
        </div>
        <button
          className="preview-toggle"
          onClick={() => setExpanded(!expanded)}
        >
          {expanded ? "Hide preview" : "Show preview"}
        </button>
      </div>

      {/* Column chips */}
      <div style={{ padding: "0 1rem 0.85rem", display: "flex", flexWrap: "wrap" }}>
        {source.columns.map((col) => (
          <span key={col} className="col-chip">{col}</span>
        ))}
      </div>

      {/* Expandable data preview */}
      {expanded && (
        <div style={{ borderTop: "1px solid var(--border)" }}>
          <DataPreview columns={source.columns} rows={source.sample_rows} />
        </div>
      )}
    </div>
  );
}
