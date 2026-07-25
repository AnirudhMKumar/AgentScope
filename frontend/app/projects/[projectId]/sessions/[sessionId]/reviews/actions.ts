"use server";

import { revalidatePath } from "next/cache";
import { redirect } from "next/navigation";
import { z } from "zod";
import { AgentScopeApiError, api } from "@/lib/api/client";
import type { ReviewFinding } from "@/lib/api/review-contracts";

const ids = z.object({
  projectId: z.string().uuid(),
  sessionId: z.string().uuid(),
  runId: z.string().uuid().optional(),
  findingId: z.string().uuid().optional(),
});

type LockedDecision = Pick<
  ReviewFinding,
  "decision" | "decided_by" | "decided_at" | "decision_note"
>;

export type DecisionState = {
  status: "idle" | "error" | "success";
  message: string;
  lockedDecision?: LockedDecision;
};

export async function startReviewAction(formData: FormData): Promise<never> {
  const parsed = ids
    .pick({ projectId: true, sessionId: true })
    .parse(Object.fromEntries(formData));
  const run = await api.startReview(parsed.projectId, parsed.sessionId);
  redirect(
    `/projects/${parsed.projectId}/sessions/${parsed.sessionId}/reviews/${run.id}`,
  );
}

function lockedDecision(finding: ReviewFinding): LockedDecision {
  return {
    decision: finding.decision,
    decided_by: finding.decided_by,
    decided_at: finding.decided_at,
    decision_note: finding.decision_note,
  };
}

export async function decideFindingAction(
  _state: DecisionState,
  formData: FormData,
): Promise<DecisionState> {
  const parsed = ids
    .required({ runId: true, findingId: true })
    .safeParse(Object.fromEntries(formData));
  const decision = z
    .enum(["accepted", "rejected"])
    .safeParse(formData.get("decision"));
  const decidedBy = z
    .string()
    .trim()
    .min(1)
    .max(200)
    .safeParse(formData.get("decidedBy"));
  const note = z
    .string()
    .trim()
    .max(2000)
    .safeParse(formData.get("note") ?? "");
  if (
    !parsed.success ||
    !decision.success ||
    !decidedBy.success ||
    !note.success
  ) {
    return {
      status: "error",
      message:
        "Enter a reviewer identifier and select a valid final decision.",
    };
  }

  const path = `/projects/${parsed.data.projectId}/sessions/${parsed.data.sessionId}/reviews/${parsed.data.runId}`;
  try {
    const finding = await api.decideFinding(
      parsed.data.projectId,
      parsed.data.sessionId,
      parsed.data.runId,
      parsed.data.findingId,
      {
        decision: decision.data,
        decided_by: decidedBy.data,
        note: note.data || null,
      },
    );
    revalidatePath(path);
    return {
      status: "success",
      message: "Final decision recorded and locked.",
      lockedDecision: lockedDecision(finding),
    };
  } catch (error) {
    if (
      error instanceof AgentScopeApiError &&
      error.status === 409 &&
      error.code === "review_decision_conflict"
    ) {
      const run = await api.review(
        parsed.data.projectId,
        parsed.data.sessionId,
        parsed.data.runId,
      );
      const finding = run.findings.find(
        (candidate) => candidate.id === parsed.data.findingId,
      );
      if (finding?.decision) {
        revalidatePath(path);
        return {
          status: "success",
          message: "A final decision was already recorded and is locked.",
          lockedDecision: lockedDecision(finding),
        };
      }
    }
    return {
      status: "error",
      message:
        error instanceof AgentScopeApiError
          ? error.message
          : "The final decision could not be recorded.",
    };
  }
}
