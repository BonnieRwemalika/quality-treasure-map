"use client";

import DataSourceCard from "./DataSourceCard";
import step1Data from "@/data/step1-collect.json";
import { DataSource } from "@/lib/types";

interface Step1Data {
  sources: DataSource[];
}

const SOURCE_WHAT_WE_LEARN: Record<string, string> = {
  leapfrog: "We learn the C-section rate, episiotomy rate, and newborn safety numbers for hospitals across Massachusetts.",
  cms_care_compare: "We learn about serious safety problems — called \"adverse events\" — that happened to moms during or after birth.",
  cdc_wonder: "We learn how many babies in Massachusetts were born too early (premature) or too small.",
  nppes: "We learn which baby doctors (OB/GYNs) work at which hospitals, so we can connect doctor records to hospital grades.",
  masshealth: "We learn how well lower-income families were supported with prenatal checkups and postpartum (after-birth) visits.",
};

export default function Step1Content() {
  const data = step1Data as Step1Data;
  const totalRecords = data.sources.reduce((sum, s) => sum + s.record_count, 0);

  return (
    <div>
      {/* Explanation section */}
      <div className="explain-section">
        <h2>Step 1: Find the Facts</h2>
        <p>
          Before we can grade a hospital, we need facts about how they do things. We get these
          facts from public websites — just like how your school posts test scores online so
          parents can see them.
        </p>
        <p>We collect facts from 5 places:</p>

        <div className="explain-highlight">
          <strong>MA Birth Report</strong> — The state government writes down what happens at
          every birth in Massachusetts. This tells us how many C-sections each hospital does, how
          many moms get prenatal checkups, and more. This is our best source because it covers
          every single hospital.
        </div>

        <div className="explain-highlight">
          <strong>CMS Care Compare</strong> — The federal government tracks how safe each
          hospital is. They count serious problems that happen to moms during birth.
          CMS stands for Centers for Medicare and Medicaid Services — a big government agency.
        </div>

        <div className="explain-highlight">
          <strong>CDC WONDER</strong> — The national health agency tracks things like how many
          babies are born too early or too small. CDC stands for Centers for Disease Control and
          Prevention. This data covers the whole state, not individual hospitals.
        </div>

        <div className="explain-highlight">
          <strong>NPPES Provider Registry</strong> — This is like a phone book for doctors. It
          tells us which baby doctors (called OB/GYNs) work at which hospitals. NPPES stands for
          National Plan and Provider Enumeration System.
        </div>

        <div className="explain-highlight">
          <strong>MassHealth Reports</strong> — Massachusetts health insurance for lower-income
          families reports how well their partner hospitals do on prenatal (before birth)
          checkups and postpartum (after birth) visits.
        </div>
      </div>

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
        <div key={source.name}>
          {SOURCE_WHAT_WE_LEARN[source.name] && (
            <div className="explain-example" style={{ marginBottom: "0.4rem" }}>
              <strong>What we learn from this:</strong> {SOURCE_WHAT_WE_LEARN[source.name]}
            </div>
          )}
          <DataSourceCard source={source} />
        </div>
      ))}
    </div>
  );
}
