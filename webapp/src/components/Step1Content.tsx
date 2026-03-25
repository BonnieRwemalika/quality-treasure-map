"use client";

import DataSourceCard from "./DataSourceCard";
import step1Data from "@/data/step1-collect.json";
import { DataSource } from "@/lib/types";

interface Step1Data {
  sources: DataSource[];
}

const SOURCE_WHAT_WE_LEARN: Record<string, string> = {
  leapfrog: "Provides cesarean section rates, episiotomy rates, and newborn complication rates for Massachusetts hospitals.",
  cms_care_compare: "Provides patient safety indicator (PSI) scores measuring serious adverse events during hospitalization.",
  cdc_wonder: "Provides state-level birth outcome data including preterm birth rates and low birthweight rates.",
  nppes: "Provides the OB/GYN provider registry — linking individual obstetricians and gynecologists to their affiliated facilities.",
  masshealth: "Provides HEDIS quality measures from Medicaid managed care organizations, including prenatal and postpartum care rates.",
};

export default function Step1Content() {
  const data = step1Data as Step1Data;
  const totalRecords = data.sources.reduce((sum, s) => sum + s.record_count, 0);

  return (
    <div>
      {/* Explanation section */}
      <div className="explain-section">
        <h2>Step 1: Collect the Data</h2>
        <p>
          Before we can score a facility, we need measurable data about their clinical performance.
          All of the data we use is publicly available — published by government agencies, accreditation
          organizations, and quality reporting programs.
        </p>
        <p>We pull data from 5 sources:</p>

        <div className="explain-highlight">
          <strong>MA Department of Public Health Birth Report</strong> — The Massachusetts DPH
          publishes an annual report covering every birth in the state. It includes facility-level
          cesarean delivery rates, VBAC (vaginal birth after cesarean) rates, prenatal care
          adequacy, preterm birth rates, and low birthweight rates. This is our most comprehensive
          source — it covers all 40+ maternity hospitals.
        </div>

        <div className="explain-highlight">
          <strong>CMS Care Compare</strong> — The Centers for Medicare & Medicaid Services (CMS)
          publishes hospital-level patient safety indicators (PSIs), which measure rates of
          serious complications including maternal morbidity.
        </div>

        <div className="explain-highlight">
          <strong>CDC WONDER</strong> — The Centers for Disease Control and Prevention (CDC)
          provides state-level natality data including preterm birth rates and low birthweight
          rates. Because this data is state-level rather than facility-level, it is classified
          as Tier 2 (proxy) evidence.
        </div>

        <div className="explain-highlight">
          <strong>NPPES NPI Registry</strong> — The National Plan and Provider Enumeration System
          maintains the registry of all healthcare providers. We use it to identify OB/GYN
          physicians in Massachusetts and link them to their affiliated facilities.
        </div>

        <div className="explain-highlight">
          <strong>MassHealth EQR Reports</strong> — Massachusetts Medicaid (MassHealth) publishes
          annual External Quality Review reports with HEDIS measures from managed care
          organizations, including prenatal care timeliness and postpartum visit completion rates.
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
