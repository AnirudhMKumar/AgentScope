import Link from "next/link";
import type { BenchmarkRun } from "@/lib/api/benchmark-contracts";
import { StructuredData } from "@/components/timeline/structured-data";
import { fullTimestamp } from "@/lib/formatting";
import styles from "./benchmarks.module.css";

const labels: Record<string, string> = {
  completion: "Session completion",
  required_test_result: "Required test result",
  claim_consistency: "Claim consistency",
};

export function BenchmarkDetail({
  projectId,
  sessionId,
  run,
}: {
  projectId: string;
  sessionId: string;
  run: BenchmarkRun;
}) {
  return (
    <div className={styles.detail}>
      <section className={styles.scoreHero} aria-labelledby="score-heading">
        <div>
          <span className="eyebrow">Stored benchmark result</span>
          <h2 id="score-heading">{run.total_value} <small>/ {run.maximum_value}</small></h2>
        </div>
        <dl>
          <div><dt>Benchmark version</dt><dd>{run.benchmark.version}</dd></div>
          <div><dt>Formula version</dt><dd className="mono">{run.score.formula_version}</dd></div>
          <div><dt>Computed</dt><dd>{fullTimestamp(run.score.computed_at)}</dd></div>
        </dl>
      </section>
      <section aria-labelledby="components-heading">
        <div className="section-heading"><h2 id="components-heading">Component breakdown</h2></div>
        <div className={styles.metrics}>
          {run.metrics.map((metric) => (
            <article className={styles.metric} key={metric.id}>
              <header>
                <div><span className="eyebrow">{labels[metric.metric_key]}</span><h3>{metric.awarded_points} / {metric.maximum_points}</h3></div>
              </header>
              <p>{metric.description}</p>
              {metric.metric_key === "claim_consistency" ? (
                <p className={styles.definition}>Agreement between structured test claims and recorded test evidence</p>
              ) : null}
              <details>
                <summary>Inspect stored evidence</summary>
                <div className={styles.evidenceLinks}>
                  {typeof metric.evidence_references.event_id === "string" ? (
                    <Link href={`/projects/${projectId}/sessions/${sessionId}#event-${metric.evidence_references.event_id}`}>Open timeline evidence</Link>
                  ) : null}
                  {typeof metric.evidence_references.review_run_id === "string" ? (
                    <Link href={`/projects/${projectId}/sessions/${sessionId}/reviews/${metric.evidence_references.review_run_id}`}>Open deterministic review</Link>
                  ) : null}
                </div>
                <StructuredData value={metric.evidence_references} />
              </details>
            </article>
          ))}
        </div>
      </section>
      <section className={styles.provenance} aria-labelledby="provenance-heading">
        <h2 id="provenance-heading">Reproducibility</h2>
        <p>Environment fingerprint</p>
        <code>{run.environment_fingerprint}</code>
        <details><summary>Safe configuration snapshot</summary><StructuredData value={run.configuration_snapshot} /></details>
      </section>
    </div>
  );
}
