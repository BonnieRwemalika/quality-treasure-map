import Link from "next/link";

const steps = [
  {
    id: 1,
    title: "Find the Facts",
    description: "We collect public report cards about each hospital from 5 different government websites.",
    badge: "5 sources",
    stepClass: "step-1",
    label: "01",
  },
  {
    id: 2,
    title: "Organize the Facts",
    description: "We match each fact to the right hospital and the right ACOG rule.",
    badge: "160 records",
    stepClass: "step-2",
    label: "02",
  },
  {
    id: 3,
    title: "Give the Grades",
    description: "We compare each hospital's numbers to what ACOG says they should be.",
    badge: "10 hospitals graded",
    stepClass: "step-3",
    label: "03",
  },
];

const domains = [
  {
    title: "Labor & Delivery",
    question: "Is the hospital careful about when they do C-sections?",
    color: "var(--accent)",
  },
  {
    title: "Prenatal Care",
    question: "Does the hospital check on moms early and often during pregnancy?",
    color: "var(--purple)",
  },
  {
    title: "Maternal Safety",
    question: "Does the hospital have plans ready for emergencies?",
    color: "var(--green)",
  },
  {
    title: "Postpartum Care",
    question: "Does the hospital take care of moms after the baby is born?",
    color: "var(--yellow)",
  },
  {
    title: "Gynecologic Care",
    question: "Does the hospital do screenings and use safe surgery methods?",
    color: "var(--orange)",
  },
  {
    title: "Equity & Mental Health",
    question: "Does the hospital treat all patients fairly and check on mental health?",
    color: "var(--red)",
  },
];

export default function Home() {
  return (
    <main className="page-container">
      {/* Header */}
      <div className="page-header">
        <div className="region-badge">Massachusetts OB/GYN</div>
        <h1 className="gradient-text">How We Grade Hospitals on Baby Care</h1>
        <p>A plain-English guide to hospital quality scoring</p>
      </div>

      {/* Story intro */}
      <div className="explain-section" style={{ marginBottom: "2rem" }}>
        <p>
          When you go to a hospital to have a baby, how do you know if that hospital is good at
          taking care of you and your baby?
        </p>
        <p>
          There is a group of doctors called <strong>ACOG</strong> (American College of
          Obstetricians and Gynecologists) who wrote the rulebook for how baby care should work.
          We use that rulebook to grade every hospital in Massachusetts — the same way a teacher
          uses a rubric to grade a test.
        </p>
        <p>
          Here is how we do it, step by step:
        </p>
      </div>

      {/* Pipeline cards */}
      <div className="pipeline-wrapper" style={{ marginBottom: "3rem" }}>
        <div className="connector-line" aria-hidden="true" />

        {steps.map((step) => (
          <Link
            key={step.id}
            href={`/step/${step.id}`}
            style={{ display: "block", textDecoration: "none", color: "inherit" }}
          >
            <div className={`step-card ${step.stepClass}`}>
              <div className="step-card-header">
                <div className={`step-badge ${step.stepClass}`}>{step.label}</div>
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
        ))}
      </div>

      {/* Domain cards */}
      <div style={{ marginBottom: "2rem" }}>
        <h2 style={{ fontSize: "1.15rem", fontWeight: 700, color: "var(--text)", marginBottom: "0.4rem" }}>
          What ACOG Rules Do We Check?
        </h2>
        <p style={{ color: "var(--muted)", fontSize: "0.88rem", marginBottom: "1rem" }}>
          ACOG groups its rules into 6 subjects — kind of like the subjects you have in school.
          Every hospital gets graded in each one.
        </p>

        <div className="domain-grid">
          {domains.map((d) => (
            <div key={d.title} className="domain-card">
              <h4 style={{ color: d.color }}>{d.title}</h4>
              <p>{d.question}</p>
            </div>
          ))}
        </div>
      </div>

      {/* Footer */}
      <p className="page-footer">
        Data sourced from MA Birth Report, CMS Care Compare, CDC WONDER, NPPES, and MassHealth ·{" "}
        Scored against ACOG Practice Bulletins
      </p>
    </main>
  );
}
