import Link from "next/link";
import { ShieldCheck } from "lucide-react";
import type { ReviewRunSummary } from "@/lib/api/review-contracts";
import { startReviewAction } from "@/app/projects/[projectId]/sessions/[sessionId]/reviews/actions";
import styles from "./reviews.module.css";

export function ReviewPanel({ projectId, sessionId, runs }: { projectId: string; sessionId: string; runs: ReviewRunSummary[] }) {
  return <section aria-labelledby="reviews-heading" className={styles.section}>
    <div className="section-heading"><div><span className="eyebrow">Deterministic review</span><h2 id="reviews-heading">Claim consistency</h2></div><span className="count">{runs.length} review {runs.length === 1 ? "run" : "runs"}</span></div>
    <div className={styles.panel}>
      {runs.length ? <ul className={styles.runList}>{runs.map((run) => <li key={run.id}><Link href={`/projects/${projectId}/sessions/${sessionId}/reviews/${run.id}`}><ShieldCheck size={18} aria-hidden="true" /><span><strong>{run.result?.replaceAll("_", " ") ?? run.status}</strong><small>{run.rule_set_version} · {run.finding_count} finding{run.finding_count === 1 ? "" : "s"}</small></span></Link></li>)}</ul> : <p className={styles.empty}>No review has been run for this session.</p>}
      <form action={startReviewAction}><input type="hidden" name="projectId" value={projectId} /><input type="hidden" name="sessionId" value={sessionId} /><button className="button primary" type="submit">{runs.length ? "Open deterministic review" : "Run deterministic review"}</button></form>
    </div>
  </section>;
}
