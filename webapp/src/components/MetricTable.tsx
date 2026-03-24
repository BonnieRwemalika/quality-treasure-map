"use client";

import { useState, useMemo } from "react";
import { MetricRecord } from "@/lib/types";

interface MetricTableProps {
  records: MetricRecord[];
}

const TIER_COLORS: Record<string, string> = {
  T1: "bg-green-900 text-green-300",
  T2: "bg-yellow-900 text-yellow-300",
  T3: "bg-red-900 text-red-300",
};

const DOMAIN_LABELS: Record<string, string> = {
  labor_delivery: "Labor & Delivery",
  prenatal: "Prenatal",
  maternal_safety: "Maternal Safety",
  postpartum: "Postpartum",
  gynecologic: "Gynecologic",
  equity_mental_health: "Equity & Mental Health",
};

export default function MetricTable({ records }: MetricTableProps) {
  const [search, setSearch] = useState("");
  const [domainFilter, setDomainFilter] = useState("all");
  const [tierFilter, setTierFilter] = useState("all");
  const [typeFilter, setTypeFilter] = useState("all");

  const domains = useMemo(() => {
    return Array.from(new Set(records.map((r) => r.domain))).sort();
  }, [records]);

  const tiers = useMemo(() => {
    return Array.from(new Set(records.map((r) => r.data_tier))).sort();
  }, [records]);

  const types = useMemo(() => {
    return Array.from(new Set(records.map((r) => r.entity_type))).sort();
  }, [records]);

  const filtered = useMemo(() => {
    return records.filter((r) => {
      if (domainFilter !== "all" && r.domain !== domainFilter) return false;
      if (tierFilter !== "all" && r.data_tier !== tierFilter) return false;
      if (typeFilter !== "all" && r.entity_type !== typeFilter) return false;
      if (search) {
        const q = search.toLowerCase();
        return (
          r.entity_name.toLowerCase().includes(q) ||
          r.guideline_id.toLowerCase().includes(q) ||
          r.domain.toLowerCase().includes(q) ||
          r.data_source.toLowerCase().includes(q)
        );
      }
      return true;
    });
  }, [records, search, domainFilter, tierFilter, typeFilter]);

  const displayRows = filtered.slice(0, 100);

  return (
    <div className="space-y-3">
      {/* Filters */}
      <div className="flex flex-wrap gap-2">
        <input
          type="text"
          placeholder="Search entity, guideline, domain..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          className="flex-1 min-w-48 rounded-lg bg-gray-800 border border-gray-700 text-sm text-gray-200 placeholder-gray-500 px-3 py-2 focus:outline-none focus:border-blue-500"
        />
        <select
          value={domainFilter}
          onChange={(e) => setDomainFilter(e.target.value)}
          className="rounded-lg bg-gray-800 border border-gray-700 text-sm text-gray-200 px-3 py-2 focus:outline-none focus:border-blue-500"
        >
          <option value="all">All Domains</option>
          {domains.map((d) => (
            <option key={d} value={d}>
              {DOMAIN_LABELS[d] ?? d}
            </option>
          ))}
        </select>
        <select
          value={tierFilter}
          onChange={(e) => setTierFilter(e.target.value)}
          className="rounded-lg bg-gray-800 border border-gray-700 text-sm text-gray-200 px-3 py-2 focus:outline-none focus:border-blue-500"
        >
          <option value="all">All Tiers</option>
          {tiers.map((t) => (
            <option key={t} value={t}>
              {t}
            </option>
          ))}
        </select>
        <select
          value={typeFilter}
          onChange={(e) => setTypeFilter(e.target.value)}
          className="rounded-lg bg-gray-800 border border-gray-700 text-sm text-gray-200 px-3 py-2 focus:outline-none focus:border-blue-500"
        >
          <option value="all">All Types</option>
          {types.map((t) => (
            <option key={t} value={t}>
              {t}
            </option>
          ))}
        </select>
      </div>

      {/* Count */}
      <p className="text-xs text-gray-500">
        Showing {displayRows.length} of {filtered.length} records
        {filtered.length !== records.length && ` (filtered from ${records.length} total)`}
      </p>

      {/* Table */}
      <div className="overflow-x-auto rounded-lg border border-gray-800">
        <table className="w-full text-xs">
          <thead>
            <tr className="bg-gray-900 border-b border-gray-700">
              <th className="text-left py-2.5 px-3 font-medium text-gray-400">Entity</th>
              <th className="text-left py-2.5 px-3 font-medium text-gray-400">Type</th>
              <th className="text-left py-2.5 px-3 font-medium text-gray-400">Guideline</th>
              <th className="text-left py-2.5 px-3 font-medium text-gray-400">Domain</th>
              <th className="text-right py-2.5 px-3 font-medium text-gray-400">Value</th>
              <th className="text-center py-2.5 px-3 font-medium text-gray-400">Tier</th>
              <th className="text-left py-2.5 px-3 font-medium text-gray-400">Source</th>
            </tr>
          </thead>
          <tbody>
            {displayRows.map((r, i) => (
              <tr
                key={i}
                className={`border-b border-gray-800 ${
                  i % 2 === 0 ? "bg-gray-950" : "bg-gray-900/50"
                }`}
              >
                <td className="py-2 px-3 text-gray-200 font-medium max-w-48 truncate">
                  {r.entity_name}
                </td>
                <td className="py-2 px-3 text-gray-400">{r.entity_type}</td>
                <td className="py-2 px-3 text-blue-400 font-mono">{r.guideline_id}</td>
                <td className="py-2 px-3 text-gray-300">
                  {DOMAIN_LABELS[r.domain] ?? r.domain}
                </td>
                <td className="py-2 px-3 text-right text-gray-200">
                  {typeof r.metric_value === "number"
                    ? r.metric_value.toFixed(1)
                    : r.metric_value}
                  {r.metric_unit === "percent" ? "%" : ` ${r.metric_unit}`}
                </td>
                <td className="py-2 px-3 text-center">
                  <span
                    className={`inline-block rounded px-1.5 py-0.5 text-xs font-bold ${
                      TIER_COLORS[r.data_tier] ?? "bg-gray-800 text-gray-300"
                    }`}
                  >
                    {r.data_tier}
                  </span>
                </td>
                <td className="py-2 px-3 text-gray-500 max-w-40 truncate">
                  {r.data_source}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {filtered.length === 0 && (
          <div className="py-8 text-center text-sm text-gray-500">
            No records match your filters.
          </div>
        )}
      </div>
    </div>
  );
}
