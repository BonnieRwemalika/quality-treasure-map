"use client";

import MetricTable from "./MetricTable";
import step2Data from "@/data/step2-transform.json";
import { MetricRecord } from "@/lib/types";

interface Step2Data {
  metric_records: MetricRecord[];
  entity_summary: {
    facility_count: number;
    provider_count: number;
  };
}

const TIER_COLORS: Record<string, string> = {
  T1: "text-green-400",
  T2: "text-yellow-400",
  T3: "text-red-400",
};

export default function Step2Content() {
  const data = step2Data as Step2Data;
  const records = data.metric_records;
  const summary = data.entity_summary;

  // Compute tier counts
  const tierCounts = records.reduce<Record<string, number>>((acc, r) => {
    acc[r.data_tier] = (acc[r.data_tier] ?? 0) + 1;
    return acc;
  }, {});

  // Compute domain counts
  const domainCounts = records.reduce<Record<string, number>>((acc, r) => {
    acc[r.domain] = (acc[r.domain] ?? 0) + 1;
    return acc;
  }, {});

  return (
    <div className="space-y-6">
      {/* Summary stats */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <div className="rounded-lg bg-gray-900 border border-gray-800 p-4">
          <div className="text-2xl font-black text-white">{records.length}</div>
          <div className="text-xs text-gray-400 mt-0.5">Metric Records</div>
        </div>
        <div className="rounded-lg bg-gray-900 border border-gray-800 p-4">
          <div className="text-2xl font-black text-white">{summary.facility_count}</div>
          <div className="text-xs text-gray-400 mt-0.5">Facilities</div>
        </div>
        <div className="rounded-lg bg-gray-900 border border-gray-800 p-4">
          <div className="text-2xl font-black text-white">{summary.provider_count}</div>
          <div className="text-xs text-gray-400 mt-0.5">Providers</div>
        </div>
        <div className="rounded-lg bg-gray-900 border border-gray-800 p-4">
          <div className="text-2xl font-black text-white">{Object.keys(domainCounts).length}</div>
          <div className="text-xs text-gray-400 mt-0.5">Clinical Domains</div>
        </div>
      </div>

      {/* Tier breakdown */}
      <div className="rounded-lg bg-gray-900 border border-gray-800 p-4">
        <h2 className="text-xs font-semibold uppercase tracking-wider text-gray-400 mb-3">
          Evidence Tier Breakdown
        </h2>
        <div className="flex gap-6">
          {Object.entries(tierCounts)
            .sort(([a], [b]) => a.localeCompare(b))
            .map(([tier, count]) => (
              <div key={tier} className="flex items-center gap-2">
                <span
                  className={`text-lg font-black ${TIER_COLORS[tier] ?? "text-gray-300"}`}
                >
                  {tier}
                </span>
                <span className="text-sm text-gray-300 font-medium">{count}</span>
                <span className="text-xs text-gray-500">records</span>
              </div>
            ))}
        </div>
        <div className="mt-2 text-xs text-gray-500">
          T1 = direct clinical measure · T2 = proxy measure · T3 = state-level aggregate
        </div>
      </div>

      {/* Metric records table */}
      <div>
        <h2 className="text-xs font-semibold uppercase tracking-wider text-gray-400 mb-3">
          Normalized Metric Records
        </h2>
        <MetricTable records={records} />
      </div>
    </div>
  );
}
