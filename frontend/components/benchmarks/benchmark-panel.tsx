"use client";

import { Gauge } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useActionState, useEffect } from "react";
import {
  startBenchmarkAction,
  type StartBenchmarkActionResult,
} from "@/app/projects/[projectId]/sessions/[sessionId]/benchmarks/actions";
import type { BenchmarkRunSummary } from "@/lib/api/benchmark-contracts";
import styles from "./benchmarks.module.css";

export function BenchmarkPanel({
  projectId,
  sessionId,
  sessionStatus,
  reviewReady,
  runs,
}: {
  projectId: string;
  sessionId: string;
  sessionStatus: string;
  reviewReady: boolean;
  runs: BenchmarkRunSummary[];
}) {
  const router = useRouter();
  const [actionResult, formAction, pending] = useActionState<
    StartBenchmarkActionResult | null,
    FormData
  >(startBenchmarkAction, null);
  const terminal = ["succeeded", "failed", "cancelled"].includes(sessionStatus);
  const eligible = terminal && reviewReady;

  useEffect(() => {
    if (actionResult?.ok) {
      router.push(
        `/projects/${projectId}/sessions/${sessionId}/benchmarks/${actionResult.runId}`,
      );
    }
  }, [actionResult, projectId, router, sessionId]);

  return (
    <section aria-labelledby="benchmarks-heading" className={styles.section}>
      <div className="section-heading">
        <div>
          <span className="eyebrow">Deterministic benchmark</span>
          <h2 id="benchmarks-heading">Benchmark score</h2>
        </div>
        <span className="count">{runs.length} stored result{runs.length === 1 ? "" : "s"}</span>
      </div>
      <div className={styles.panel}>
        {runs.length ? (
          <ul className={styles.runList}>
            {runs.map((run) => (
              <li key={run.id}>
                <Link
                  href={`/projects/${projectId}/sessions/${sessionId}/benchmarks/${run.id}`}
                >
                  <Gauge size={18} aria-hidden="true" />
                  <span>
                    <strong>{run.total_value} / {run.maximum_value}</strong>
                    <small>{run.benchmark.version} · {run.benchmark.formula_version}</small>
                  </span>
                </Link>
              </li>
            ))}
          </ul>
        ) : (
          <p className={styles.empty}>
            {!terminal
              ? "This session must reach a terminal state before evaluation."
              : !reviewReady
                ? "Complete the deterministic claim-consistency review before evaluation."
                : "This eligible session has not been evaluated."}
          </p>
        )}
        <form action={formAction}>
          <input type="hidden" name="projectId" value={projectId} />
          <input type="hidden" name="sessionId" value={sessionId} />
          <button className="button primary" type="submit" disabled={!eligible || pending}>
            {pending
              ? "Evaluating benchmark…"
              : runs.length
                ? "Open benchmark score"
                : "Run benchmark evaluation"}
          </button>
          {actionResult && !actionResult.ok ? (
            <p
              className={styles.actionError}
              data-error-code={actionResult.code}
              role="alert"
            >
              {actionResult.message}
            </p>
          ) : null}
        </form>
      </div>
    </section>
  );
}
