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
    <div className="rounded-lg bg-gray-900 border border-gray-800 overflow-hidden">
      <div className="p-4">
        <div className="flex items-start justify-between gap-4">
          <div>
            <h3 className="text-sm font-semibold text-white">{displayName}</h3>
            <div className="mt-1 flex items-center gap-3 text-xs text-gray-400">
              <span>
                <span className="font-medium text-gray-200">{source.record_count}</span>{" "}
                records
              </span>
              <span>
                <span className="font-medium text-gray-200">{source.columns.length}</span>{" "}
                columns
              </span>
            </div>
          </div>
          <button
            onClick={() => setExpanded(!expanded)}
            className="flex-shrink-0 text-xs text-blue-400 hover:text-blue-300 font-medium py-1 px-2 rounded border border-blue-800 hover:border-blue-600 transition-colors"
          >
            {expanded ? "Hide preview" : "Show preview"}
          </button>
        </div>

        {/* Column chips */}
        <div className="mt-3 flex flex-wrap gap-1.5">
          {source.columns.map((col) => (
            <span
              key={col}
              className="inline-block text-xs bg-gray-800 text-gray-300 rounded px-2 py-0.5 font-mono"
            >
              {col}
            </span>
          ))}
        </div>
      </div>

      {/* Expandable data preview */}
      {expanded && (
        <div className="border-t border-gray-800">
          <DataPreview columns={source.columns} rows={source.sample_rows} />
        </div>
      )}
    </div>
  );
}
