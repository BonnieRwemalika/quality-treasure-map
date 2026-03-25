import { notFound } from "next/navigation";
import StepPageClient from "./StepPageClient";
import reproduceData from "@/data/reproduce.json";
import { ReproduceContent } from "@/lib/types";

interface Props {
  params: { id: string };
}

export default function StepPage({ params }: Props) {
  const stepId = params.id;
  if (!["1", "2", "3"].includes(stepId)) notFound();

  const stepNum = parseInt(stepId, 10);

  return (
    <StepPageClient
      activeStep={stepNum}
      reproduceContent={reproduceData as unknown as ReproduceContent}
    />
  );
}
