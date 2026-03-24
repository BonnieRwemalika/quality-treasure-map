"use client";

import { EntityScore, DomainScore } from "@/lib/types";

interface ScoreBreakdownProps {
  facility: EntityScore;
}

const DOMAIN_LABELS: Record<string, string> = {
  labor_delivery: "Labor & Delivery",
  prenatal: "Prenatal Care",
  maternal_safety: "Maternal Safety",
  postpartum: "Postpartum",
  gynecologic: "Gynecologic",
  equity_mental_health: "Equity & Mental Health",
};

const DOMAIN_WEIGHTS: Record<string, number> = {
  labor_delivery: 0.25,
  prenatal: 0.2,
  maternal_safety: 0.2,
  postpartum: 0.15,
  gynecologic: 0.1,
  equity_mental_health: 0.1,
};

function ScoreBar({ value, max = 100 }: { value: number; max?: number }) {
  const pct = Math.min(100, Math.max(0, (value / max) * 100));
  const color =
    pct >= 80 ? "bg-green-500" : pct >= 60 ? "bg-yellow-500" : "bg-red-500";

  return (
    <div className="flex items-center gap-2">
      <div className="flex-1 h-2 bg-gray-800 rounded-full overflow-hidden">
        <div
          className={`h-full rounded-full ${color} transition-all`}
          style={{ width: `${pct}%` }}
        />
      </div>
      <span className="text-sm font-bold text-gray-200 w-12 text-right">
        {value.toFixed(1)}
      </span>
    </div>
  );
}

function TierBadge({
  tier,
  count,
}: {
  tier: string;
  count: number;
}) {
  if (count === 0) return null;
  const colors: Record<string, string> = {
    T1: "bg-green-900 text-green-300 border-green-700",
    T2: "bg-yellow-900 text-yellow-300 border-yellow-700",
    T3: "bg-red-900 text-red-300 border-red-700",
  };
  return (
    <span
      className={`inline-flex items-center gap-1 rounded px-1.5 py-0.5 text-xs font-semibold border ${
        colors[tier] ?? "bg-gray-800 text-gray-300"
      }`}
    >
      <span>{tier}</span>
      <span className="opacity-75">×{count}</span>
    </span>
  );
}

function DomainRow({
  domainKey,
  domain,
}: {
  domainKey: string;
  domain: DomainScore;
}) {
  const label = DOMAIN_LABELS[domainKey] ?? domainKey;
  const weight = DOMAIN_WEIGHTS[domainKey];

  return (
    <div className="rounded-lg bg-gray-900 border border-gray-800 p-4">
      <div className="flex items-start justify-between gap-4 mb-2">
        <div>
          <h4 className="text-sm font-semibold text-white">{label}</h4>
          <p className="text-xs text-gray-500 mt-0.5">
            {domain.guideline_count} guidelines
            {weight !== undefined && ` · weight ${(weight * 100).toFixed(0)}%`}
            {` · coverage ${domain.coverage_pct.toFixed(0)}%`}
          </p>
        </div>
        <div className="flex gap-1.5 flex-shrink-0">
          <TierBadge tier="T1" count={domain.t1} />
          <TierBadge tier="T2" count={domain.t2} />
          <TierBadge tier="T3" count={domain.t3} />
        </div>
      </div>
      <ScoreBar value={domain.score} />
    </div>
  );
}

export default function ScoreBreakdown({ facility }: ScoreBreakdownProps) {
  const compositeScore = facility.composite_score ?? 0;
  const compositeColor =
    compositeScore >= 80
      ? "text-green-400"
      : compositeScore >= 60
      ? "text-yellow-400"
      : "text-red-400";

  const domainEntries = Object.entries(facility.domain_scores);

  return (
    <div className="space-y-4">
      {/* Composite score header */}
      <div className="rounded-xl bg-gray-900 border border-gray-800 p-5">
        <div className="flex items-start justify-between gap-4">
          <div>
            <h3 className="text-lg font-bold text-white">{facility.entity_name}</h3>
            <p className="text-xs text-gray-500 mt-1">
              {facility.entity_type} · ID {facility.entity_id} · Scored{" "}
              {facility.scored_at ? new Date(facility.scored_at).toLocaleDateString() : "—"}
            </p>
            <div className="flex gap-3 mt-2">
              <span className="text-xs text-gray-400">
                Coverage:{" "}
                <span className="text-gray-200 font-medium">
                  {facility.coverage_pct?.toFixed(0) ?? "—"}%
                </span>
              </span>
              <span className="text-xs text-gray-400">
                Basis:{" "}
                <span className="text-gray-200 font-medium">{facility.score_basis}</span>
              </span>
            </div>
          </div>
          <div className="text-right">
            <div className={`text-4xl font-black ${compositeColor}`}>
              {compositeScore.toFixed(1)}
            </div>
            <div className="text-xs text-gray-500 mt-0.5">composite score</div>
          </div>
        </div>

        {/* Overall score bar */}
        <div className="mt-4">
          <ScoreBar value={compositeScore} />
        </div>
      </div>

      {/* Domain breakdown */}
      {domainEntries.length > 0 && (
        <div>
          <h4 className="text-xs font-semibold uppercase tracking-wider text-gray-400 mb-2">
            Domain Scores
          </h4>
          <div className="space-y-2">
            {domainEntries.map(([key, domain]) => (
              <DomainRow key={key} domainKey={key} domain={domain} />
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
