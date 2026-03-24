"use client";

import Link from "next/link";
import StepNav from "./StepNav";
import ReproducePanel from "./ReproducePanel";
import { ReproduceContent } from "@/lib/types";

interface SidebarProps {
  activeStep: number;
  reproduceContent: ReproduceContent;
}

export default function Sidebar({ activeStep, reproduceContent }: SidebarProps) {
  return (
    <aside className="w-64 min-h-screen bg-gray-900 border-r border-gray-800 flex-shrink-0">
      <div className="p-4 sticky top-0">
        {/* Logo / Home link */}
        <Link href="/" className="block mb-6">
          <div className="text-sm font-bold text-white leading-tight">ACOG Quality</div>
          <div className="text-xs text-gray-400">Scoring System</div>
        </Link>

        {/* Step navigation */}
        <StepNav activeStep={activeStep} />

        {/* How to Reproduce panel */}
        <ReproducePanel activeStep={activeStep} content={reproduceContent} />
      </div>
    </aside>
  );
}
