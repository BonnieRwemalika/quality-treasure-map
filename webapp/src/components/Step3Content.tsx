"use client";

import { useState } from "react";
import ScoreBreakdown from "./ScoreBreakdown";
import step3Data from "@/data/step3-scores.json";
import { EntityScore } from "@/lib/types";

export default function Step3Content() {
  const facilities = step3Data as EntityScore[];
  const [selectedId, setSelectedId] = useState<string>(
    facilities[0]?.entity_id ?? ""
  );

  const selected = facilities.find((f) => f.entity_id === selectedId) ?? facilities[0];

  function scoreColor(score: number | null): string {
    if (score === null) return "text-gray-500";
    if (score >= 80) return "text-green-400";
    if (score >= 60) return "text-yellow-400";
    return "text-red-400";
  }

  return (
    <div className="space-y-6">
      {/* Summary stat */}
      <div className="grid grid-cols-3 gap-4">
        <div className="rounded-lg bg-gray-900 border border-gray-800 p-4">
          <div className="text-2xl font-black text-white">{facilities.length}</div>
          <div className="text-xs text-gray-400 mt-0.5">Facilities Scored</div>
        </div>
        <div className="rounded-lg bg-gray-900 border border-gray-800 p-4">
          <div className="text-2xl font-black text-green-400">
            {Math.max(...facilities.map((f) => f.composite_score ?? 0)).toFixed(1)}
          </div>
          <div className="text-xs text-gray-400 mt-0.5">Highest Score</div>
        </div>
        <div className="rounded-lg bg-gray-900 border border-gray-800 p-4">
          <div className="text-2xl font-black text-yellow-400">
            {(
              facilities.reduce((sum, f) => sum + (f.composite_score ?? 0), 0) /
              facilities.length
            ).toFixed(1)}
          </div>
          <div className="text-xs text-gray-400 mt-0.5">Average Score</div>
        </div>
      </div>

      <div className="flex gap-6">
        {/* Facility list (left) */}
        <div className="w-64 flex-shrink-0">
          <h2 className="text-xs font-semibold uppercase tracking-wider text-gray-400 mb-2">
            Facilities
          </h2>
          <div className="space-y-1">
            {facilities.map((f) => (
              <button
                key={f.entity_id}
                onClick={() => setSelectedId(f.entity_id)}
                className={`w-full text-left rounded-lg px-3 py-2.5 transition-colors ${
                  selectedId === f.entity_id
                    ? "bg-blue-600 text-white"
                    : "bg-gray-900 border border-gray-800 hover:border-gray-700 text-gray-300 hover:text-white"
                }`}
              >
                <div className="text-xs font-medium truncate">{f.entity_name}</div>
                <div
                  className={`text-sm font-black mt-0.5 ${
                    selectedId === f.entity_id
                      ? "text-blue-100"
                      : scoreColor(f.composite_score)
                  }`}
                >
                  {f.composite_score?.toFixed(1) ?? "—"}
                </div>
              </button>
            ))}
          </div>
        </div>

        {/* Score breakdown (right) */}
        <div className="flex-1 min-w-0">
          {selected && <ScoreBreakdown facility={selected} />}
        </div>
      </div>
    </div>
  );
}
