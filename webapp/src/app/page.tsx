import Link from "next/link";


const steps = [
  {
    id: 1,
    title: "Find the Facts",
    description: "We collect publicly available quality data about each hospital from 5 government and industry sources.",
    badge: "5 sources",
    stepClass: "step-1",
    label: "01",
  },
  {
    id: 2,
    title: "Organize the Facts",
    description: "We standardize each data point, link it to the correct facility, and map it to the corresponding ACOG guideline.",
    badge: "160 records",
    stepClass: "step-2",
    label: "02",
  },
  {
    id: 3,
    title: "Give the Grades",
    description: "We compare each facility's metrics against ACOG benchmarks to produce domain and composite scores.",
    badge: "10 hospitals graded",
    stepClass: "step-3",
    label: "03",
  },
];

const domains = [
  {
    title: "Labor & Delivery",
    question: "Does the facility maintain appropriate cesarean section rates and support vaginal delivery when safe?",
    color: "var(--accent)",
  },
  {
    title: "Prenatal Care",
    question: "Does the facility provide timely prenatal screenings, including gestational diabetes and preeclampsia monitoring?",
    color: "var(--purple)",
  },
  {
    title: "Maternal Safety",
    question: "Does the facility have hemorrhage protocols, VTE risk assessments, and hypertension response plans in place?",
    color: "var(--green)",
  },
  {
    title: "Postpartum Care",
    question: "Does the facility ensure timely postpartum visits, depression screening, and contraceptive counseling?",
    color: "var(--yellow)",
  },
  {
    title: "Gynecologic Care",
    question: "Does the facility maintain cervical cancer screening rates and prioritize minimally invasive surgical approaches?",
    color: "var(--orange)",
  },
  {
    title: "Equity & Mental Health",
    question: "Does the facility track outcomes by race/ethnicity, screen for perinatal depression, and address implicit bias?",
    color: "var(--red)",
  },
];

export default function Home() {
  return (
    <main className="page-container">
      {/* Header */}
      <div className="page-header">
        <div className="region-badge">Massachusetts OB/GYN</div>
        <h1 className="gradient-text">How We Score Hospital Quality for Obstetric Care</h1>
        <p>A clear guide to measuring OB/GYN provider quality against ACOG clinical standards</p>
      </div>

      {/* Story intro */}
      <div className="explain-section" style={{ marginBottom: "2rem" }}>
        <p>
          When a patient chooses a hospital for obstetric care, how can they tell whether that
          facility delivers high-quality outcomes?
        </p>
        <p>
          <strong>ACOG</strong> (the American College of Obstetricians and Gynecologists) publishes
          clinical guidelines that define the standard of care for obstetrics and gynecology. We
          use those guidelines as a scoring rubric to evaluate every maternity hospital in
          Massachusetts — comparing what each facility actually does against what ACOG says they
          should do.
        </p>
        <p>
          Here is how the scoring process works, step by step:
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
          ACOG Clinical Domains We Evaluate
        </h2>
        <p style={{ color: "var(--muted)", fontSize: "0.88rem", marginBottom: "1rem" }}>
          ACOG organizes its clinical guidelines into 6 domains. Each facility is evaluated
          across all domains where data is available.
        </p>

        <div className="domain-grid">
          {domains.map((d) => (
            <div key={d.title} className="domain-card">
              <h4 style={{ color: d.color }}>{d.title}</h4>
              <p>{d.question}</p>
            </div>
          ))}
        </div>

        {/* Coverage dashboard link */}
        <div style={{ marginTop: "1.25rem", textAlign: "center" }}>
          <Link
            href="/coverage"
            style={{
              display: "inline-flex",
              alignItems: "center",
              gap: "0.4rem",
              fontSize: "0.88rem",
              color: "var(--accent)",
              textDecoration: "none",
              fontWeight: 500,
            }}
          >
            View State Coverage Dashboard
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
              <polyline points="9 18 15 12 9 6" />
            </svg>
          </Link>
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
