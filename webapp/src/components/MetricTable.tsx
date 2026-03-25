"use client";

import { useState, useMemo } from "react";
import { MetricRecord } from "@/lib/types";

interface MetricTableProps {
  records: MetricRecord[];
}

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

  const domains = useMemo(() => Array.from(new Set(records.map((r) => r.domain))).sort(), [records]);
  const tiers = useMemo(() => Array.from(new Set(records.map((r) => r.data_tier))).sort(), [records]);
  const types = useMemo(() => Array.from(new Set(records.map((r) => r.entity_type))).sort(), [records]);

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
    <div>
      {/* Filters */}
      <div className="filter-row">
        <input
          type="text"
          placeholder="Search entity, guideline, domain..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          className="filter-input"
        />
        <select
          value={domainFilter}
          onChange={(e) => setDomainFilter(e.target.value)}
          className="filter-select"
        >
          <option value="all">All Domains</option>
          {domains.map((d) => (
            <option key={d} value={d}>{DOMAIN_LABELS[d] ?? d}</option>
          ))}
        </select>
        <select
          value={tierFilter}
          onChange={(e) => setTierFilter(e.target.value)}
          className="filter-select"
        >
          <option value="all">All Tiers</option>
          {tiers.map((t) => <option key={t} value={t}>{t}</option>)}
        </select>
        <select
          value={typeFilter}
          onChange={(e) => setTypeFilter(e.target.value)}
          className="filter-select"
        >
          <option value="all">All Types</option>
          {types.map((t) => <option key={t} value={t}>{t}</option>)}
        </select>
      </div>

      {/* Count */}
      <p style={{ fontSize: "0.72rem", color: "var(--muted)", marginBottom: "0.5rem" }}>
        Showing {displayRows.length} of {filtered.length} records
        {filtered.length !== records.length && ` (filtered from ${records.length} total)`}
      </p>

      {/* Table */}
      <div className="data-table-wrap">
        <table className="data-table">
          <thead>
            <tr>
              <th>Entity</th>
              <th>Type</th>
              <th>Guideline</th>
              <th>Domain</th>
              <th className="right">Value</th>
              <th className="center">Tier</th>
              <th>Source</th>
            </tr>
          </thead>
          <tbody>
            {displayRows.map((r, i) => (
              <tr key={i}>
                <td style={{ maxWidth: "180px", overflow: "hidden", textOverflow: "ellipsis" }}>
                  {r.entity_name}
                </td>
                <td className="muted">{r.entity_type}</td>
                <td className="mono">{r.guideline_id}</td>
                <td>{DOMAIN_LABELS[r.domain] ?? r.domain}</td>
                <td className="right">
                  {typeof r.metric_value === "number"
                    ? r.metric_value.toFixed(1)
                    : r.metric_value}
                  {r.metric_unit === "percent" ? "%" : ` ${r.metric_unit}`}
                </td>
                <td className="center">
                  <span className={`tier-badge ${r.data_tier}`}>{r.data_tier}</span>
                </td>
                <td
                  className="muted"
                  style={{ maxWidth: "140px", overflow: "hidden", textOverflow: "ellipsis" }}
                >
                  {r.data_source}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {filtered.length === 0 && (
          <div
            style={{
              padding: "2rem",
              textAlign: "center",
              fontSize: "0.85rem",
              color: "var(--muted)",
            }}
          >
            No records match your filters.
          </div>
        )}
      </div>
    </div>
  );
}
