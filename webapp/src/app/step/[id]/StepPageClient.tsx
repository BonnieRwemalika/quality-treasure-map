"use client";

import { useState } from "react";
import Link from "next/link";
import Step1Content from "@/components/Step1Content";
import Step2Content from "@/components/Step2Content";
import Step3Content from "@/components/Step3Content";
import StateSelector from "@/components/StateSelector";
import { ReproduceContent, ReproduceStep } from "@/lib/types";

interface Props {
  activeStep: number;
  reproduceContent: ReproduceContent;
}

const STEPS = [
  {
    id: 1,
    title: "Step 1: Collect the Data",
    description: "Publicly available quality data is collected from 5 government and industry sources.",
    badge: "5 sources",
  },
  {
    id: 2,
    title: "Step 2: Standardize and Map",
    description: "Each data point is linked to the correct facility and mapped to the corresponding ACOG guideline.",
    badge: "160 records",
  },
  {
    id: 3,
    title: "Step 3: Score Against Benchmarks",
    description: "Each facility's metrics are compared to ACOG standards and rolled up into domain and composite scores.",
    badge: "10 facilities scored",
  },
];

const STEP_CLASS = ["step-1", "step-2", "step-3"];
const STEP_LABEL = ["01", "02", "03"];

/* ── Left column: Data Sources ─────────────────────── */
function DataSourcesColumn({ step, reproduceStep }: { step: number; reproduceStep: ReproduceStep }) {
  const colors = ["var(--accent)", "var(--purple)", "var(--green)"];
  const color = colors[step - 1] ?? "var(--accent)";

  const SOURCE_PLAIN: Record<string, { label: string; blurb: string }> = {
    leapfrog: { label: "MA Birth Report", blurb: "C-section rates, episiotomy rates, and newborn safety across MA hospitals" },
    cms_care_compare: { label: "CMS Care Compare", blurb: "Serious safety problems reported to the federal government" },
    cdc_wonder: { label: "CDC WONDER", blurb: "Statewide data on premature births and low-weight babies" },
    nppes: { label: "NPPES Provider Registry", blurb: "Which OB/GYN doctors work at which hospitals" },
    masshealth: { label: "MassHealth Reports", blurb: "Prenatal and postpartum visit rates for lower-income families" },
  };

  if (step === 1 && reproduceStep.sources) {
    return (
      <div className="step-left-col">
        <h4 className="section-title">Where the facts come from</h4>
        {reproduceStep.sources.map((src, i) => {
          const plain = SOURCE_PLAIN[src.name] ?? { label: src.name, blurb: src.access_method };
          return (
            <div key={i} className="ds-chip">
              <div style={{ display: "flex", alignItems: "center", gap: "0.45rem" }}>
                <div className="ds-chip-icon" style={{ background: `${color}20`, color }}>
                  {plain.label.charAt(0)}
                </div>
                <div>
                  <div className="ds-chip-name">{plain.label}</div>
                  <div className="ds-chip-desc">{plain.blurb}</div>
                </div>
              </div>
              {src.update_frequency && (
                <div className="ds-chip-badge" style={{ background: `${color}15`, color }}>
                  {src.update_frequency}
                </div>
              )}
            </div>
          );
        })}
      </div>
    );
  }

  if (step === 2) {
    return (
      <div className="step-left-col">
        <h4 className="section-title">What gets organized</h4>
        <div className="ds-chip">
          <div className="ds-chip-name">Hospital ID matching</div>
          <div className="ds-chip-desc">We use CMS IDs and addresses to connect facts from different sources to the same hospital</div>
        </div>
        <div className="ds-chip">
          <div className="ds-chip-name">ACOG rule matching</div>
          <div className="ds-chip-desc">Each fact is labeled with the ACOG guideline it is evidence for</div>
        </div>
        <div className="ds-chip">
          <div className="ds-chip-name">Trustworthiness label</div>
          <div className="ds-chip-desc">T1 = directly measured, T2 = estimated, T3 = self-reported</div>
        </div>
        <div className="ds-chip">
          <div className="ds-chip-name">Subject grouping</div>
          <div className="ds-chip-desc">Each fact is grouped into one of 6 subjects: Labor, Prenatal, Safety, Postpartum, Gynecologic, or Equity</div>
        </div>
      </div>
    );
  }

  if (step === 3) {
    const weights = reproduceStep.domain_weights;
    const tiers = reproduceStep.tier_multipliers;
    return (
      <div className="step-left-col">
        {weights && (
          <>
            <h4 className="section-title">Subject weights (how much each counts)</h4>
            {Object.entries(weights).map(([domain, weight]) => (
              <div key={domain} className="ds-chip" style={{ display: "flex", justifyContent: "space-between", alignItems: "center", padding: "0.45rem 0.65rem" }}>
                <span className="ds-chip-name" style={{ textTransform: "capitalize", fontSize: "0.74rem" }}>
                  {domain.replace(/_/g, " ")}
                </span>
                <span style={{ color, fontWeight: 700, fontSize: "0.82rem" }}>
                  {(weight * 100).toFixed(0)}%
                </span>
              </div>
            ))}
          </>
        )}
        {tiers && (
          <>
            <h4 className="section-title" style={{ marginTop: "1rem" }}>Trustworthiness multipliers</h4>
            {Object.entries(tiers).map(([tier, mult]) => (
              <div key={tier} className="ds-chip" style={{ display: "flex", justifyContent: "space-between", alignItems: "center", padding: "0.45rem 0.65rem" }}>
                <span className={`tier-badge ${tier}`}>{tier}</span>
                <span style={{ color: "var(--muted)", fontWeight: 600, fontSize: "0.82rem" }}>x{mult}</span>
              </div>
            ))}
          </>
        )}
      </div>
    );
  }

  return <div className="step-left-col" />;
}

/* ── Right column: Reproduce Steps ─────────────────── */
function ReproduceColumn({ step, reproduceStep }: { step: number; reproduceStep: ReproduceStep }) {
  const colors = ["var(--accent)", "var(--purple)", "var(--green)"];
  const color = colors[step - 1] ?? "var(--accent)";

  return (
    <div className="step-right-col">
      <div className="side-panel-inline">
        <h4 style={{ color }}>Try it yourself</h4>

        {/* Why */}
        <div className="repro-section">
          <p className="repro-label">Why</p>
          <p className="repro-text" style={{ fontSize: "0.8rem" }}>{reproduceStep.why}</p>
        </div>

        {/* Scoring formulas (Step 3) */}
        {reproduceStep.scoring_formulas && (
          <div className="repro-section">
            <p className="repro-label">Formulas</p>
            {Object.entries(reproduceStep.scoring_formulas).map(([k, v]) => (
              <div key={k} style={{ marginBottom: "0.5rem" }}>
                <p className="formula-label">{k.replace(/_/g, " ")}</p>
                <div className="code-block" style={{ fontSize: "0.68rem", padding: "0.45rem 0.65rem" }}>{v}</div>
              </div>
            ))}
          </div>
        )}

        {/* Missing data rules (Step 3) */}
        {(reproduceStep as unknown as { missing_data_rules?: string[] }).missing_data_rules && (
          <div className="repro-section">
            <p className="repro-label">Missing Data Rules</p>
            <ul style={{ margin: 0, paddingLeft: "1rem" }}>
              {((reproduceStep as unknown as { missing_data_rules: string[] }).missing_data_rules).map((r, i) => (
                <li key={i} style={{ fontSize: "0.78rem", color: "var(--text)", marginBottom: "0.2rem" }}>{r}</li>
              ))}
            </ul>
          </div>
        )}

        {/* Entity resolution (Step 2) */}
        {(reproduceStep as unknown as { entity_resolution?: string }).entity_resolution && (
          <div className="repro-section">
            <p className="repro-label">Entity Resolution</p>
            <p className="repro-text" style={{ fontSize: "0.8rem" }}>
              {(reproduceStep as unknown as { entity_resolution: string }).entity_resolution}
            </p>
          </div>
        )}

        {/* Command */}
        {(reproduceStep as unknown as { reproduce_command?: string }).reproduce_command && (
          <div className="repro-section">
            <p className="repro-label">Command</p>
            <div className="code-block" style={{ fontSize: "0.72rem", padding: "0.5rem 0.7rem" }}>
              $ {(reproduceStep as unknown as { reproduce_command: string }).reproduce_command}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

export default function StepPageClient({ activeStep, reproduceContent }: Props) {
  const [selectedState, setSelectedState] = useState("MA");

  return (
    <main className="page-container">
      {/* Back link */}
      <div style={{ marginBottom: "1.5rem" }}>
        <Link
          href="/"
          style={{
            display: "inline-flex", alignItems: "center", gap: "0.35rem",
            fontSize: "0.82rem", color: "var(--muted)", textDecoration: "none",
          }}
        >
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
            <polyline points="15 18 9 12 15 6" />
          </svg>
          Back to overview
        </Link>
      </div>

      {/* Page header */}
      <div className="page-header" style={{ marginBottom: "2rem" }}>
        <div style={{ display: "flex", alignItems: "center", justifyContent: "center", gap: "0.75rem", marginBottom: "1rem" }}>
          <div className="region-badge">OB/GYN Quality</div>
          <StateSelector selected={selectedState} onChange={setSelectedState} />
        </div>
        <h1 className="gradient-text">How We Grade Hospitals on Baby Care</h1>
        <p>Click a step below to see exactly how it works.</p>
      </div>

      {/* Pipeline steps */}
      <div className="pipeline-wrapper">
        <div className="connector-line" aria-hidden="true" />

        {STEPS.map((step) => {
          const idx = step.id - 1;
          const stepClass = STEP_CLASS[idx] ?? "step-1";
          const label = STEP_LABEL[idx] ?? "0X";
          const isActive = step.id === activeStep;
          const stepKey = `step${step.id}` as keyof ReproduceContent;
          const reproduceStep = reproduceContent[stepKey];

          return (
            <div
              key={step.id}
              className={`step-card ${stepClass} ${isActive ? "active" : ""}`}
            >
              {/* Header row */}
              <div className="step-card-header">
                <div className={`step-badge ${stepClass}`}>{label}</div>
                <div className="step-card-meta">
                  <div className="step-card-title-row">
                    {isActive ? (
                      <h2 className="step-card-title">{step.title}</h2>
                    ) : (
                      <Link href={`/step/${step.id}`} style={{ textDecoration: "none", color: "inherit" }}>
                        <h2 className="step-card-title" style={{ color: "var(--muted)" }}>{step.title}</h2>
                      </Link>
                    )}
                    <span className="step-info-badge">{step.badge}</span>
                  </div>
                  <p className="step-card-desc">{step.description}</p>
                </div>
                <div className="step-card-actions">
                  {!isActive && (
                    <Link href={`/step/${step.id}`} style={{ lineHeight: 0, color: "var(--muted)" }}>
                      <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                        <polyline points="9 18 15 12 9 6" />
                      </svg>
                    </Link>
                  )}
                  {isActive && (
                    <svg className="chevron open" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                      <polyline points="6 9 12 15 18 9" />
                    </svg>
                  )}
                </div>
              </div>

              {/* Expanded: 3-column layout */}
              {isActive && (
                <div className="step-detail open">
                  <div className="step-detail-inner">
                    <div className="step-three-col">
                      {/* Left: Data Sources */}
                      <DataSourcesColumn step={step.id} reproduceStep={reproduceStep} />

                      {/* Center: Main Content */}
                      <div style={{ minWidth: 0 }}>
                        {step.id === 1 && <Step1Content />}
                        {step.id === 2 && <Step2Content />}
                        {step.id === 3 && <Step3Content state={selectedState} />}
                      </div>

                      {/* Right: Reproduce Steps */}
                      <ReproduceColumn step={step.id} reproduceStep={reproduceStep} />
                    </div>
                  </div>
                </div>
              )}
            </div>
          );
        })}
      </div>

      {/* Footer */}
      <p className="page-footer">
        Data sourced from MA Birth Report, CMS Care Compare, CDC WONDER, NPPES, and MassHealth ·{" "}
        Scored against ACOG Practice Bulletins
      </p>
    </main>
  );
}
