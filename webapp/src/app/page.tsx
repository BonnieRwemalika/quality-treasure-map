import Link from "next/link";
import type { StepCardConfig } from "@/components/StepCard";

const steps: StepCardConfig[] = [
  {
    id: 1,
    title: "Step 1: Collect",
    description:
      "Raw data collected from Leapfrog, CMS Care Compare, CDC WONDER, and the NPPES NPI registry.",
    badge: "3 sources · 21 records",
  },
  {
    id: 2,
    title: "Step 2: Transform",
    description:
      "Raw sources normalized into a unified entity/metric model with guideline IDs, domains, tiers, and benchmarks.",
    badge: "160 metric records",
  },
  {
    id: 3,
    title: "Step 3: Score",
    description:
      "Metrics scored against ACOG clinical benchmarks, rolled up by domain and weighted into composite scores.",
    badge: "10 facilities scored",
  },
];

const STEP_CLASS = ["step-1", "step-2", "step-3"];
const STEP_LABEL = ["01", "02", "03"];

export default function Home() {
  return (
    <main className="page-container">
      {/* Header */}
      <div className="page-header">
        <div className="region-badge">Massachusetts OB/GYN</div>
        <h1 className="gradient-text">ACOG Quality Scoring</h1>
        <p>
          Transparent, reproducible quality scoring for OB/GYN providers and facilities in
          Massachusetts — scored against American College of Obstetricians and Gynecologists
          clinical guidelines.
        </p>
      </div>

      {/* Transparency note */}
      <div className="transparency-note">
        <h2>Why transparency matters</h2>
        <p>
          Every score in this system can be traced back to its source data, transformation logic,
          and scoring formula. Each step below shows exactly what data was collected, how it was
          standardized, and how scores were computed — so anyone can verify or reproduce the
          results.
        </p>
      </div>

      {/* Pipeline cards */}
      <div className="pipeline-wrapper">
        <div className="connector-line" aria-hidden="true" />

        {steps.map((step, idx) => {
          const stepClass = STEP_CLASS[idx] ?? "step-1";
          const label = STEP_LABEL[idx] ?? "0X";
          return (
            <Link
              key={step.id}
              href={`/step/${step.id}`}
              style={{ display: "block", textDecoration: "none", color: "inherit" }}
            >
              <div className={`step-card ${stepClass}`}>
                <div className="step-card-header">
                  <div className={`step-badge ${stepClass}`}>{label}</div>
                  <div className="step-card-meta">
                    <div className="step-card-title-row">
                      <h2 className="step-card-title">{step.title}</h2>
                      <span className="step-info-badge">{step.badge}</span>
                    </div>
                    <p className="step-card-desc">{step.description}</p>
                  </div>
                  <div style={{ flexShrink: 0 }}>
                    <svg
                      width="18"
                      height="18"
                      viewBox="0 0 24 24"
                      fill="none"
                      stroke="currentColor"
                      strokeWidth="2"
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      style={{ color: "var(--muted)" }}
                    >
                      <polyline points="9 18 15 12 9 6" />
                    </svg>
                  </div>
                </div>
              </div>
            </Link>
          );
        })}
      </div>

      {/* Footer */}
      <p className="page-footer">
        Data sourced from Leapfrog Group, CMS Care Compare, CDC WONDER, and NPPES ·{" "}
        Scored against ACOG Practice Bulletins
      </p>
    </main>
  );
}
