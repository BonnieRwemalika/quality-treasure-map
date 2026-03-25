"use client";

import { useState } from "react";
import Link from "next/link";
import SlidePanel from "@/components/SlidePanel";
import Step1Content from "@/components/Step1Content";
import Step2Content from "@/components/Step2Content";
import Step3Content from "@/components/Step3Content";
import { ReproduceContent } from "@/lib/types";

interface Props {
  activeStep: number;
  reproduceContent: ReproduceContent;
}

const STEPS = [
  {
    id: 1,
    title: "Step 1: Collect",
    description: "Raw data collected from Leapfrog, CMS Care Compare, CDC WONDER, and the NPPES NPI registry.",
    badge: "3 sources · 21 records",
  },
  {
    id: 2,
    title: "Step 2: Transform",
    description: "Raw sources normalized into a unified entity/metric model with guideline IDs, domains, tiers, and benchmarks.",
    badge: "160 metric records",
  },
  {
    id: 3,
    title: "Step 3: Score",
    description: "Metrics scored against ACOG clinical benchmarks, rolled up by domain and weighted into composite scores.",
    badge: "10 facilities scored",
  },
];

const STEP_CLASS = ["step-1", "step-2", "step-3"];
const STEP_LABEL = ["01", "02", "03"];

export default function StepPageClient({ activeStep, reproduceContent }: Props) {
  const [panelOpen, setPanelOpen] = useState(false);
  const [panelStep, setPanelStep] = useState(activeStep);

  function openPanel(stepId: number) {
    setPanelStep(stepId);
    setPanelOpen(true);
  }

  return (
    <>
      <main className="page-container">
        {/* Back link */}
        <div style={{ marginBottom: "1.5rem" }}>
          <Link
            href="/"
            style={{
              display: "inline-flex",
              alignItems: "center",
              gap: "0.35rem",
              fontSize: "0.82rem",
              color: "var(--muted)",
              textDecoration: "none",
              transition: "color 0.15s",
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
          <div className="region-badge">Massachusetts OB/GYN</div>
          <h1 className="gradient-text">ACOG Quality Scoring</h1>
          <p>Select a step to explore the pipeline. Click &ldquo;Reproduce&rdquo; to see how to run it yourself.</p>
        </div>

        {/* Pipeline */}
        <div className="pipeline-wrapper">
          <div className="connector-line" aria-hidden="true" />

          {STEPS.map((step) => {
            const idx = step.id - 1;
            const stepClass = STEP_CLASS[idx] ?? "step-1";
            const label = STEP_LABEL[idx] ?? "0X";
            const isActive = step.id === activeStep;

            return (
              <div
                key={step.id}
                className={`step-card ${stepClass} ${isActive ? "active" : ""}`}
              >
                {/* Header row */}
                <div
                  className="step-card-header"
                  style={{ cursor: "pointer" }}
                  onClick={() => {
                    if (!isActive) {
                      // Navigate to that step via link click — handled by Link below
                    }
                  }}
                >
                  <div className={`step-badge ${stepClass}`}>{label}</div>

                  <div className="step-card-meta">
                    <div className="step-card-title-row">
                      {isActive ? (
                        <h2 className="step-card-title">{step.title}</h2>
                      ) : (
                        <Link
                          href={`/step/${step.id}`}
                          style={{ textDecoration: "none", color: "inherit" }}
                        >
                          <h2 className="step-card-title" style={{ color: "var(--muted)" }}>
                            {step.title}
                          </h2>
                        </Link>
                      )}
                      <span className="step-info-badge">{step.badge}</span>
                    </div>
                    <p className="step-card-desc">{step.description}</p>
                  </div>

                  <div className="step-card-actions">
                    <button
                      className="reproduce-btn"
                      onClick={(e) => {
                        e.stopPropagation();
                        openPanel(step.id);
                      }}
                    >
                      Reproduce
                    </button>
                    {!isActive && (
                      <Link
                        href={`/step/${step.id}`}
                        style={{ lineHeight: 0, color: "var(--muted)" }}
                        onClick={(e) => e.stopPropagation()}
                      >
                        <svg
                          width="18"
                          height="18"
                          viewBox="0 0 24 24"
                          fill="none"
                          stroke="currentColor"
                          strokeWidth="2"
                          strokeLinecap="round"
                          strokeLinejoin="round"
                        >
                          <polyline points="9 18 15 12 9 6" />
                        </svg>
                      </Link>
                    )}
                    {isActive && (
                      <svg
                        className="chevron open"
                        width="20"
                        height="20"
                        viewBox="0 0 24 24"
                        fill="none"
                        stroke="currentColor"
                        strokeWidth="2"
                        strokeLinecap="round"
                        strokeLinejoin="round"
                      >
                        <polyline points="6 9 12 15 18 9" />
                      </svg>
                    )}
                  </div>
                </div>

                {/* Expanded content */}
                {isActive && (
                  <div className="step-detail open">
                    <div className="step-detail-inner">
                      {step.id === 1 && <Step1Content />}
                      {step.id === 2 && <Step2Content />}
                      {step.id === 3 && <Step3Content />}
                    </div>
                  </div>
                )}
              </div>
            );
          })}
        </div>

        {/* Footer */}
        <p className="page-footer">
          Data sourced from Leapfrog Group, CMS Care Compare, CDC WONDER, and NPPES ·{" "}
          Scored against ACOG Practice Bulletins
        </p>
      </main>

      {/* Slide panel */}
      <SlidePanel
        open={panelOpen}
        onClose={() => setPanelOpen(false)}
        activeStep={panelStep}
        content={reproduceContent}
      />
    </>
  );
}
