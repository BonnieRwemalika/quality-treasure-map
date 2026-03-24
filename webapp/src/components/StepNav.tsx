"use client";

import Link from "next/link";

const steps = [
  { id: 1, label: "Step 1: Collect", description: "Raw data from public sources" },
  { id: 2, label: "Step 2: Transform", description: "Normalize into metrics" },
  { id: 3, label: "Step 3: Score", description: "Score against ACOG standards" },
];

interface StepNavProps {
  activeStep: number;
}

export default function StepNav({ activeStep }: StepNavProps) {
  return (
    <nav className="space-y-1">
      <p className="text-xs font-semibold uppercase tracking-wider text-gray-400 mb-3 px-2">
        Pipeline Steps
      </p>
      {steps.map((step) => {
        const isActive = activeStep === step.id;
        return (
          <Link
            key={step.id}
            href={`/step/${step.id}`}
            className={`block rounded-lg px-3 py-2.5 transition-colors ${
              isActive
                ? "bg-blue-600 text-white"
                : "text-gray-300 hover:bg-gray-800 hover:text-white"
            }`}
          >
            <div className="text-sm font-medium">{step.label}</div>
            <div
              className={`text-xs mt-0.5 ${
                isActive ? "text-blue-100" : "text-gray-500"
              }`}
            >
              {step.description}
            </div>
          </Link>
        );
      })}
    </nav>
  );
}
