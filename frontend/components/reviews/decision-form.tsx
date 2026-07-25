"use client";

import { useActionState } from "react";
import type { ReviewFinding } from "@/lib/api/review-contracts";
import {
  decideFindingAction,
  type DecisionState,
} from "@/app/projects/[projectId]/sessions/[sessionId]/reviews/actions";
import styles from "./reviews.module.css";

const initialState: DecisionState = { status: "idle", message: "" };

export function DecisionForm({
  projectId,
  sessionId,
  runId,
  finding,
}: {
  projectId: string;
  sessionId: string;
  runId: string;
  finding: ReviewFinding;
}) {
  const [state, action, pending] = useActionState(
    decideFindingAction,
    initialState,
  );
  const finalDecision = finding.decision
    ? {
        decision: finding.decision,
        decided_by: finding.decided_by,
        decided_at: finding.decided_at,
        decision_note: finding.decision_note,
      }
    : state.lockedDecision;

  if (finalDecision?.decision) {
    return (
      <div className={styles.locked}>
        <strong>Final human decision: {finalDecision.decision}</strong>
        <span>
          Recorded by {finalDecision.decided_by} at {finalDecision.decided_at}
        </span>
        {finalDecision.decision_note ? (
          <p>{finalDecision.decision_note}</p>
        ) : null}
        <small>This decision is locked and cannot be changed or deleted.</small>
      </div>
    );
  }

  return (
    <form action={action} className={styles.decision}>
      <h3>Record final human decision</h3>
      <p>
        The automated finding remains unchanged whichever decision is selected.
      </p>
      <input type="hidden" name="projectId" value={projectId} />
      <input type="hidden" name="sessionId" value={sessionId} />
      <input type="hidden" name="runId" value={runId} />
      <input type="hidden" name="findingId" value={finding.id} />
      <label>
        Reviewer identifier
        <input name="decidedBy" required maxLength={200} />
      </label>
      <label>
        Optional note
        <textarea name="note" maxLength={2000} rows={3} />
      </label>
      <div className={styles.actions}>
        <button
          className="button primary"
          name="decision"
          value="accepted"
          disabled={pending}
        >
          Accept finding
        </button>
        <button
          className="button"
          name="decision"
          value="rejected"
          disabled={pending}
        >
          Reject finding
        </button>
      </div>
      {state.message ? (
        <p role={state.status === "error" ? "alert" : "status"}>
          {state.message}
        </p>
      ) : null}
    </form>
  );
}
