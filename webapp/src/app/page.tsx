import Link from "next/link";

const steps = [
  {
    id: 1,
    title: "Step 1: Collect",
    description:
      "Raw data collected from Leapfrog, CMS Care Compare, CDC WONDER, and the NPPES NPI registry.",
    icon: "01",
    color: "border-blue-700 hover:border-blue-500",
    badge: "3 sources · 21 records",
  },
  {
    id: 2,
    title: "Step 2: Transform",
    description:
      "Raw sources normalized into a unified entity/metric model with guideline IDs, domains, tiers, and benchmarks.",
    icon: "02",
    color: "border-purple-700 hover:border-purple-500",
    badge: "160 metric records",
  },
  {
    id: 3,
    title: "Step 3: Score",
    description:
      "Metrics scored against ACOG clinical benchmarks, rolled up by domain and weighted into composite scores.",
    icon: "03",
    color: "border-green-700 hover:border-green-500",
    badge: "10 facilities scored",
  },
];

export default function Home() {
  return (
    <main className="flex-1 p-8 md:p-16">
      <div className="max-w-3xl mx-auto">
        {/* Header */}
        <div className="mb-12">
          <div className="inline-block text-xs font-semibold uppercase tracking-widest text-blue-400 bg-blue-950 border border-blue-800 rounded-full px-3 py-1 mb-4">
            Massachusetts OB/GYN
          </div>
          <h1 className="text-4xl font-black text-white mb-3">
            ACOG Quality Scoring
          </h1>
          <p className="text-lg text-gray-400 leading-relaxed">
            Transparent, reproducible quality scoring for OB/GYN providers and
            facilities in Massachusetts — scored against American College of
            Obstetricians and Gynecologists clinical guidelines.
          </p>
        </div>

        {/* Transparency note */}
        <div className="rounded-xl bg-gray-900 border border-gray-800 p-5 mb-8">
          <h2 className="text-sm font-semibold text-gray-200 mb-2">
            Why transparency matters
          </h2>
          <p className="text-sm text-gray-400 leading-relaxed">
            Every score in this system can be traced back to its source data,
            transformation logic, and scoring formula. Each step below shows
            exactly what data was collected, how it was standardized, and how
            scores were computed — so anyone can verify or reproduce the results.
          </p>
        </div>

        {/* Step cards */}
        <div className="space-y-4">
          {steps.map((step) => (
            <Link
              key={step.id}
              href={`/step/${step.id}`}
              className={`block rounded-xl bg-gray-900 border-2 ${step.color} p-6 transition-colors group`}
            >
              <div className="flex items-start gap-5">
                <div className="text-3xl font-black text-gray-600 group-hover:text-gray-400 transition-colors w-8 flex-shrink-0">
                  {step.icon}
                </div>
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-3 mb-2">
                    <h2 className="text-lg font-bold text-white">{step.title}</h2>
                    <span className="text-xs text-gray-500 bg-gray-800 rounded-full px-2 py-0.5">
                      {step.badge}
                    </span>
                  </div>
                  <p className="text-sm text-gray-400 leading-relaxed">
                    {step.description}
                  </p>
                </div>
                <div className="text-gray-600 group-hover:text-gray-400 transition-colors flex-shrink-0 mt-1">
                  <svg
                    className="w-5 h-5"
                    fill="none"
                    viewBox="0 0 24 24"
                    stroke="currentColor"
                  >
                    <path
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      strokeWidth={2}
                      d="M9 5l7 7-7 7"
                    />
                  </svg>
                </div>
              </div>
            </Link>
          ))}
        </div>

        {/* Footer note */}
        <p className="mt-10 text-xs text-gray-600 text-center">
          Data sourced from Leapfrog Group, CMS Care Compare, CDC WONDER, and NPPES ·{" "}
          Scored against ACOG Practice Bulletins
        </p>
      </div>
    </main>
  );
}
