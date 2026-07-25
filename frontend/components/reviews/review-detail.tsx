import Link from "next/link";
import type { ReviewRun } from "@/lib/api/review-contracts";
import { StructuredData } from "@/components/timeline/structured-data";
import { DecisionForm } from "./decision-form";
import styles from "./reviews.module.css";

export function ReviewDetail({ projectId, sessionId, run }: { projectId: string; sessionId: string; run: ReviewRun }) {
  return <div className={styles.detail}>
    <div className={styles.summary}><div><span>Automated result</span><strong>{run.result?.replaceAll("_", " ") ?? "pending"}</strong></div><div><span>Review status</span><strong>{run.status}</strong></div><div><span>Rule set</span><strong className="mono">{run.rule_set_version}</strong></div><div><span>Findings</span><strong>{run.finding_count}</strong></div></div>
    {run.findings.length ? run.findings.map((finding) => <article className={styles.finding} key={finding.id}>
      <header><div><span className={styles.severity}>{finding.severity} severity</span><h2>{finding.title}</h2></div><span className={styles.confidence}>Confidence {finding.confidence}</span></header>
      <p>{finding.message}</p><p className={styles.rule}>Automated rule: <code>{finding.rule_id}</code> v{finding.rule_version}. This is deterministic rule confidence, not an AI probability or human decision.</p>
      <details><summary>Why was this finding created?</summary><div className={styles.evidence}><p>Claim event <Link href={`/projects/${projectId}/sessions/${sessionId}#event-${finding.claim_event_id}`}>{finding.claim_event_id}</Link></p><p>Test event <Link href={`/projects/${projectId}/sessions/${sessionId}#event-${finding.test_event_id}`}>{finding.test_event_id}</Link></p><StructuredData value={finding.evidence_snapshot} /></div></details>
      <DecisionForm projectId={projectId} sessionId={sessionId} runId={run.id} finding={finding} />
    </article>) : <div className={styles.noFinding}><h2>No contradiction finding</h2><p>The deterministic result is <strong>{run.result?.replaceAll("_", " ")}</strong>. No human finding decision is required.</p></div>}
  </div>;
}
