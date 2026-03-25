"use client";

import DataSourceCard from "./DataSourceCard";
import step1Data from "@/data/step1-collect.json";
import { DataSource } from "@/lib/types";

interface Step1Data {
  sources: DataSource[];
}

export default function Step1Content() {
  const data = step1Data as Step1Data;

  const totalRecords = data.sources.reduce((sum, s) => sum + s.record_count, 0);

  return (
    <div>
      {/* Summary stats */}
      <div className="stat-grid" style={{ marginBottom: "1.5rem" }}>
        <div className="stat-box">
          <div className="stat-value" style={{ color: "var(--accent)" }}>
            {data.sources.length}
          </div>
          <div className="stat-label">Data Sources</div>
        </div>
        <div className="stat-box">
          <div className="stat-value">{totalRecords}</div>
          <div className="stat-label">Total Records</div>
        </div>
        <div className="stat-box">
          <div className="stat-value">
            {data.sources.reduce((sum, s) => sum + s.columns.length, 0)}
          </div>
          <div className="stat-label">Total Columns</div>
        </div>
      </div>

      {/* Data source cards */}
      <p className="section-title">Data Sources</p>
      {data.sources.map((source) => (
        <DataSourceCard key={source.name} source={source} />
      ))}
    </div>
  );
}
