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
    <div className="space-y-6">
      {/* Summary stats */}
      <div className="grid grid-cols-3 gap-4">
        <div className="rounded-lg bg-gray-900 border border-gray-800 p-4">
          <div className="text-2xl font-black text-white">{data.sources.length}</div>
          <div className="text-xs text-gray-400 mt-0.5">Data Sources</div>
        </div>
        <div className="rounded-lg bg-gray-900 border border-gray-800 p-4">
          <div className="text-2xl font-black text-white">{totalRecords}</div>
          <div className="text-xs text-gray-400 mt-0.5">Total Records</div>
        </div>
        <div className="rounded-lg bg-gray-900 border border-gray-800 p-4">
          <div className="text-2xl font-black text-white">
            {data.sources.reduce((sum, s) => sum + s.columns.length, 0)}
          </div>
          <div className="text-xs text-gray-400 mt-0.5">Total Columns</div>
        </div>
      </div>

      {/* Data source cards */}
      <div className="space-y-4">
        <h2 className="text-xs font-semibold uppercase tracking-wider text-gray-400">
          Data Sources
        </h2>
        {data.sources.map((source) => (
          <DataSourceCard key={source.name} source={source} />
        ))}
      </div>
    </div>
  );
}
