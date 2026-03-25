"use client";

import { ReproduceContent, ReproduceStep } from "@/lib/types";

interface SlidePanelProps {
  open: boolean;
  onClose: () => void;
  activeStep: number;
  content: ReproduceContent;
}

function ReproduceBody({ step, stepNum }: { step: ReproduceStep; stepNum: number }) {
  const stepColors = ["var(--accent)", "var(--purple)", "var(--green)"];
  const color = stepColors[stepNum - 1] ?? "var(--accent)";

  return (
    <div className="panel-body">
      {/* Why */}
      <div className="repro-section">
        <p className="repro-label">Why this step?</p>
        <p className="repro-text">{step.why}</p>
      </div>

      {/* Sources */}
      {step.sources && step.sources.length > 0 && (
        <div className="repro-section">
          <p className="repro-label">Data Sources</p>
          {step.sources.map((src, i) => (
            <div key={i} className="repro-source-item">
              <a
                href={src.url}
                target="_blank"
                rel="noopener noreferrer"
                className="repro-link"
                style={{ color }}
              >
                {src.name}
              </a>
              <span className="repro-source-method"> — {src.access_method}</span>
              {src.update_frequency && (
                <span className="repro-source-method"> · {src.update_frequency}</span>
              )}
              {src.columns && Object.keys(src.columns).length > 0 && (
                <div style={{ marginTop: "0.4rem", paddingLeft: "0.5rem", borderLeft: `2px solid ${color}30` }}>
                  {Object.entries(src.columns).map(([k, v]) => (
                    <div key={k} className="mapping-row">
                      <span className="mapping-key" style={{ color }}>{k}</span>
                      <span className="mapping-arrow">→</span>
                      <span className="mapping-val">{v}</span>
                    </div>
                  ))}
                </div>
              )}
            </div>
          ))}
        </div>
      )}

      {/* Column mapping */}
      {(step as unknown as { column_mapping?: Record<string, string> }).column_mapping && (
        <div className="repro-section">
          <p className="repro-label">Column Mapping</p>
          {Object.entries(
            (step as unknown as { column_mapping: Record<string, string> }).column_mapping
          ).map(([k, v]) => (
            <div key={k} className="mapping-row">
              <span className="mapping-key" style={{ color }}>{k}</span>
              <span className="mapping-arrow">→</span>
              <span className="mapping-val">{v}</span>
            </div>
          ))}
        </div>
      )}

      {/* Transformations */}
      {step.transformations && step.transformations.length > 0 && (
        <div className="repro-section">
          <p className="repro-label">Transformations</p>
          <ul style={{ margin: 0, paddingLeft: "1.1rem" }}>
            {step.transformations.map((t, i) => (
              <li key={i} className="repro-text" style={{ marginBottom: "0.25rem" }}>{t}</li>
            ))}
          </ul>
        </div>
      )}

      {/* Scoring formulas */}
      {step.scoring_formulas && (
        <div className="repro-section">
          <p className="repro-label">Scoring Formulas</p>
          <div style={{ display: "flex", flexDirection: "column", gap: "0.5rem" }}>
            {Object.entries(step.scoring_formulas).map(([k, v]) => (
              <div key={k}>
                <p className="formula-label">{k}</p>
                <div className="code-block">{v}</div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Tier multipliers */}
      {step.tier_multipliers && (
        <div className="repro-section">
          <p className="repro-label">Tier Multipliers</p>
          <div className="tier-mult-row">
            {Object.entries(step.tier_multipliers).map(([tier, mult]) => (
              <div key={tier}>
                <span
                  className="tier-badge"
                  style={{
                    background: tier === "T1" ? "rgba(74,222,128,0.12)" : tier === "T2" ? "rgba(251,191,36,0.12)" : "rgba(248,113,113,0.12)",
                    color: tier === "T1" ? "var(--green)" : tier === "T2" ? "var(--yellow)" : "var(--red)",
                  }}
                >
                  {tier}
                </span>
                <span style={{ color: "var(--muted)", fontSize: "0.8rem", marginLeft: "0.3rem" }}>×{mult}</span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Domain weights */}
      {step.domain_weights && (
        <div className="repro-section">
          <p className="repro-label">Domain Weights</p>
          {Object.entries(step.domain_weights).map(([domain, weight]) => (
            <div key={domain} className="mapping-row">
              <span className="mapping-val" style={{ flex: 1, textTransform: "capitalize" }}>
                {domain.replace(/_/g, " ")}
              </span>
              <span style={{ color, fontWeight: 600, fontSize: "0.82rem" }}>
                {(weight * 100).toFixed(0)}%
              </span>
            </div>
          ))}
        </div>
      )}

      {/* Missing data rules */}
      {(step as unknown as { missing_data_rules?: string[] }).missing_data_rules && (
        <div className="repro-section">
          <p className="repro-label">Missing Data Rules</p>
          <ul style={{ margin: 0, paddingLeft: "1.1rem" }}>
            {((step as unknown as { missing_data_rules: string[] }).missing_data_rules).map((r, i) => (
              <li key={i} className="repro-text" style={{ marginBottom: "0.25rem" }}>{r}</li>
            ))}
          </ul>
        </div>
      )}

      {/* Reproduce command */}
      {(step as unknown as { reproduce_command?: string }).reproduce_command && (
        <div className="repro-section">
          <p className="repro-label">Command</p>
          <div className="code-block">
            {(step as unknown as { reproduce_command: string }).reproduce_command}
          </div>
        </div>
      )}
    </div>
  );
}

export default function SlidePanel({ open, onClose, activeStep, content }: SlidePanelProps) {
  const stepKey = `step${activeStep}` as keyof ReproduceContent;
  const step = content[stepKey];

  const stepColors = ["var(--accent)", "var(--purple)", "var(--green)"];
  const color = stepColors[activeStep - 1] ?? "var(--accent)";

  return (
    <>
      {/* Overlay */}
      <div
        className={`slide-panel-overlay ${open ? "visible" : ""}`}
        onClick={onClose}
        aria-hidden="true"
      />

      {/* Panel */}
      <div
        className={`slide-panel ${open ? "open" : ""}`}
        role="dialog"
        aria-label="How to Reproduce"
      >
        <div className="panel-header">
          <h3 style={{ color }}>How to Reproduce — Step {activeStep}</h3>
          <button className="panel-close" onClick={onClose} aria-label="Close panel">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
              <line x1="18" y1="6" x2="6" y2="18" />
              <line x1="6" y1="6" x2="18" y2="18" />
            </svg>
          </button>
        </div>

        {step && <ReproduceBody step={step} stepNum={activeStep} />}
      </div>
    </>
  );
}
