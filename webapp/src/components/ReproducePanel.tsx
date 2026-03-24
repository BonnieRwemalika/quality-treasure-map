"use client";

import { ReproduceContent } from "@/lib/types";

interface ReproducePanelProps {
  activeStep: number;
  content: ReproduceContent;
}

export default function ReproducePanel({ activeStep, content }: ReproducePanelProps) {
  const stepKey = `step${activeStep}` as keyof ReproduceContent;
  const step = content[stepKey];

  if (!step) return null;

  return (
    <div className="mt-6 rounded-lg bg-gray-900 border border-gray-800 p-4">
      <h3 className="text-xs font-semibold uppercase tracking-wider text-gray-400 mb-3">
        How to Reproduce
      </h3>

      <div className="space-y-3">
        {/* Why */}
        <div>
          <p className="text-xs font-medium text-gray-400 mb-1">Why this step?</p>
          <p className="text-xs text-gray-300">{step.why}</p>
        </div>

        {/* Sources (Step 1) */}
        {step.sources && step.sources.length > 0 && (
          <div>
            <p className="text-xs font-medium text-gray-400 mb-1">Data Sources</p>
            <ul className="space-y-1">
              {step.sources.map((src, i) => (
                <li key={i} className="text-xs">
                  <a
                    href={src.url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="text-blue-400 hover:text-blue-300 font-medium"
                  >
                    {src.name}
                  </a>
                  <span className="text-gray-500"> — {src.access_method}</span>
                </li>
              ))}
            </ul>
          </div>
        )}

        {/* Column mapping (Step 2) */}
        {step.columns && Object.keys(step.columns).length > 0 && (
          <div>
            <p className="text-xs font-medium text-gray-400 mb-1">Column Mapping</p>
            <div className="space-y-0.5">
              {Object.entries(step.columns).map(([k, v]) => (
                <div key={k} className="flex gap-1 text-xs">
                  <span className="text-blue-400 font-mono">{k}</span>
                  <span className="text-gray-500">→</span>
                  <span className="text-gray-300">{v}</span>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Column mapping from column_mapping (Step 2 alt) */}
        {(step as unknown as { column_mapping?: Record<string, string> }).column_mapping && (
          <div>
            <p className="text-xs font-medium text-gray-400 mb-1">Column Mapping</p>
            <div className="space-y-0.5">
              {Object.entries(
                (step as unknown as { column_mapping: Record<string, string> }).column_mapping
              ).map(([k, v]) => (
                <div key={k} className="flex gap-1 text-xs">
                  <span className="text-blue-400 font-mono">{k}</span>
                  <span className="text-gray-500">→</span>
                  <span className="text-gray-300">{v}</span>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Scoring formulas (Step 3) */}
        {step.scoring_formulas && (
          <div>
            <p className="text-xs font-medium text-gray-400 mb-1">Scoring Formulas</p>
            <div className="space-y-1">
              {Object.entries(step.scoring_formulas).map(([k, v]) => (
                <div key={k}>
                  <span className="text-xs font-medium text-gray-400">{k}:</span>
                  <code className="block text-xs text-green-400 font-mono bg-gray-800 rounded px-1.5 py-0.5 mt-0.5 break-all">
                    {v}
                  </code>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Tier multipliers (Step 3) */}
        {step.tier_multipliers && (
          <div>
            <p className="text-xs font-medium text-gray-400 mb-1">Tier Multipliers</p>
            <div className="flex gap-3">
              {Object.entries(step.tier_multipliers).map(([tier, mult]) => (
                <div key={tier} className="text-xs">
                  <span
                    className={`font-bold ${
                      tier === "T1"
                        ? "text-green-400"
                        : tier === "T2"
                        ? "text-yellow-400"
                        : "text-red-400"
                    }`}
                  >
                    {tier}
                  </span>
                  <span className="text-gray-400"> ×{mult}</span>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Reproduce command */}
        {(step as unknown as { reproduce_command?: string }).reproduce_command && (
          <div>
            <p className="text-xs font-medium text-gray-400 mb-1">Command</p>
            <code className="block text-xs text-green-400 font-mono bg-gray-800 rounded px-2 py-1.5">
              {(step as unknown as { reproduce_command: string }).reproduce_command}
            </code>
          </div>
        )}
      </div>
    </div>
  );
}
