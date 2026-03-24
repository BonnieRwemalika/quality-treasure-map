import { notFound } from "next/navigation";
import Sidebar from "@/components/Sidebar";
import Step1Content from "@/components/Step1Content";
import Step2Content from "@/components/Step2Content";
import Step3Content from "@/components/Step3Content";
import reproduceData from "@/data/reproduce.json";
import { ReproduceContent } from "@/lib/types";

interface Props {
  params: { id: string };
}

const STEP_TITLES: Record<string, string> = {
  "1": "Step 1: Collect Raw Data",
  "2": "Step 2: Transform & Normalize",
  "3": "Step 3: Score Against ACOG Standards",
};

const STEP_SUBTITLES: Record<string, string> = {
  "1": "Raw records collected from public health data sources",
  "2": "Unified entity/metric model with guideline IDs, domains, and tiers",
  "3": "Composite and domain-level scores weighted by ACOG guideline tier",
};

export default function StepPage({ params }: Props) {
  const stepId = params.id;
  if (!["1", "2", "3"].includes(stepId)) notFound();

  const stepNum = parseInt(stepId, 10);
  const title = STEP_TITLES[stepId];
  const subtitle = STEP_SUBTITLES[stepId];

  return (
    <>
      <Sidebar
        activeStep={stepNum}
        reproduceContent={reproduceData as unknown as ReproduceContent}
      />
      <main className="flex-1 p-6 md:p-8 overflow-auto">
        <div className="max-w-5xl">
          {/* Page header */}
          <div className="mb-6">
            <h1 className="text-2xl font-black text-white">{title}</h1>
            <p className="text-sm text-gray-400 mt-1">{subtitle}</p>
          </div>

          {/* Step-specific content */}
          {stepNum === 1 && <Step1Content />}
          {stepNum === 2 && <Step2Content />}
          {stepNum === 3 && <Step3Content />}
        </div>
      </main>
    </>
  );
}
