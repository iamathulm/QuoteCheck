import Link from "next/link";

import styles from "./page.module.css";

const steps = [
  {
    id: "01",
    name: "Intake",
    accent: "var(--risk-low)",
    tag: "reads the note",
  },
  {
    id: "02",
    name: "Investigator",
    accent: "var(--decision-approve)",
    tag: "finds, with tools",
  },
  {
    id: "03",
    name: "Critic",
    accent: "var(--decision-request)",
    tag: "checks evidence",
  },
  {
    id: "04",
    name: "Rules",
    accent: "var(--decision-refer)",
    tag: "decide",
  },
];

const links = [
  { href: "/new-quote", label: "New quote" },
  { href: "/cases", label: "Cases" },
  { href: "/review", label: "Review" },
  { href: "/evals", label: "Evals" },
];

export default function Home() {
  return (
    <main className={styles.landing}>
      <div className={styles.gridBackdrop} aria-hidden="true" />
      <div className={styles.glowOrb} aria-hidden="true" />
      <div className={styles.grain} aria-hidden="true" />

      <div className={styles.shell}>
        <section className={styles.hero}>
          <p className={styles.kicker}>
            <span className={styles.dot} />
            Demo project&ensp;·&ensp;made-up data
          </p>

          <h1 className={styles.title}>QuoteCheck</h1>

          <p className={styles.subtitle}>
            AI agents investigate each quote and check each other&apos;s
            evidence. Written rules decide. People handle the rest.
          </p>

          <div className={styles.actions}>
            <Link href="/new-quote" className={styles.primaryBtn}>
              Submit a quote
            </Link>
            <Link href="/cases" className={styles.secondaryBtn}>
              View cases
            </Link>
          </div>
        </section>

        <section className={styles.pipelineStrip}>
          <p className={styles.stripLabel}>THE PIPELINE</p>
          <div className={styles.agentRow}>
            {steps.map((step, i) => (
              <div key={step.id} className={styles.agentNode}>
                <span
                  className={styles.agentNum}
                  style={{ color: step.accent }}
                >
                  {step.id}
                </span>
                <span className={styles.agentName}>{step.name}</span>
                <span className={styles.agentTag}>{step.tag}</span>
                {i < steps.length - 1 && (
                  <span className={styles.connector} aria-hidden="true" />
                )}
              </div>
            ))}
          </div>
        </section>

        <nav className={styles.quickNav} aria-label="Sections">
          {links.map((link) => (
            <Link key={link.href} href={link.href} className={styles.navChip}>
              {link.label}
              <svg
                width="14"
                height="14"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="2"
                strokeLinecap="round"
                aria-hidden="true"
              >
                <path d="M5 12h14M12 5l7 7-7 7" />
              </svg>
            </Link>
          ))}
        </nav>

        <footer className={styles.footer}>
          <span>All rules, guidelines and data here are made up.</span>
        </footer>
      </div>
    </main>
  );
}
