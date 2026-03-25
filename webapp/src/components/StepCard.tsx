"use client";

import { useState } from "react";
import Link from "next/link";

export interface StepCardConfig {
  id: number;
  title: string;
  description: string;
  badge: string;
}

interface StepCardProps {
  step: StepCardConfig;
  /** If true, card is expanded showing full content */
  expanded?: boolean;
  /** If provided, card header acts as a link instead of toggle */
  linkHref?: string;
  /** Called when "How to Reproduce" is clicked */
  onReproduce?: (stepId: number) => void;
  children?: React.ReactNode;
}

const STEP_CLASS = ["step-1", "step-2", "step-3"];
const STEP_LABEL = ["01", "02", "03"];

export default function StepCard({
  step,
  expanded = false,
  linkHref,
  onReproduce,
  children,
}: StepCardProps) {
  const [isOpen, setIsOpen] = useState(expanded);
  const idx = step.id - 1;
  const stepClass = STEP_CLASS[idx] ?? "step-1";
  const label = STEP_LABEL[idx] ?? "0X";

  const handleToggle = () => {
    if (!children) return;
    setIsOpen((v) => !v);
  };

  const headerContent = (
    <div className="step-card-header">
      {/* Badge */}
      <div className={`step-badge ${stepClass}`}>{label}</div>

      {/* Meta */}
      <div className="step-card-meta">
        <div className="step-card-title-row">
          <h2 className="step-card-title">{step.title}</h2>
          <span className="step-info-badge">{step.badge}</span>
        </div>
        <p className="step-card-desc">{step.description}</p>
      </div>

      {/* Actions */}
      <div className="step-card-actions">
        {onReproduce && (
          <button
            className="reproduce-btn"
            onClick={(e) => {
              e.stopPropagation();
              e.preventDefault();
              onReproduce(step.id);
            }}
          >
            Reproduce
          </button>
        )}
        {children && (
          <svg
            className={`chevron ${isOpen ? "open" : ""}`}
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
        {linkHref && !children && (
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
        )}
      </div>
    </div>
  );

  return (
    <div
      className={`step-card ${stepClass} ${isOpen ? "active" : ""}`}
      onClick={children ? handleToggle : undefined}
    >
      {linkHref && !children ? (
        <Link href={linkHref} style={{ display: "block", textDecoration: "none", color: "inherit" }}>
          {headerContent}
        </Link>
      ) : (
        headerContent
      )}

      {/* Expandable content */}
      {children && (
        <div className={`step-detail ${isOpen ? "open" : ""}`}>
          <div className="step-detail-inner">{children}</div>
        </div>
      )}
    </div>
  );
}
