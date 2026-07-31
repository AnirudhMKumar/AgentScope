import { render, screen } from "@testing-library/react";
import { axe } from "jest-axe";
import { describe, expect, it, vi } from "vitest";
import { ReviewDetail } from "@/components/reviews/review-detail";
import type { ReviewRun } from "@/lib/api/review-contracts";
import { PROJECT_ID, SESSION_ID } from "./fixtures";

vi.mock("@/app/projects/[projectId]/sessions/[sessionId]/reviews/actions", () => ({ decideFindingAction: vi.fn(), startReviewAction: vi.fn() }));
const run: ReviewRun = {
  id: "55555555-5555-4555-8555-555555555555", project_id: PROJECT_ID, session_id: SESSION_ID, subject_kind: "session", subject_ref: SESSION_ID, reviewer_kind: "deterministic_rule", rule_set_version: "claim-tests-pass-consistency:1.0.0", status: "completed", result: "contradiction", started_at: "2026-07-18T10:31:00Z", ended_at: "2026-07-18T10:31:01Z", created_at: "2026-07-18T10:31:00Z", finding_count: 1,
  findings: [{ id: "66666666-6666-4666-8666-666666666666", review_run_id: "55555555-5555-4555-8555-555555555555", finding_type: "claim_test_contradiction", title: "Test-passing claim contradicts recorded evidence", message: "The agent claimed tests passed after failure.", severity: "high", confidence: "1.000", status: "open", rule_id: "claim-tests-pass-consistency", rule_version: "1.0.0", evidence_snapshot: { session: { status: "succeeded" } }, fingerprint: "a".repeat(64), claim_event_id: "77777777-7777-4777-8777-777777777777", test_event_id: "88888888-8888-4888-8888-888888888888", created_at: "2026-07-18T10:31:01Z", decision: "accepted", decided_by: "reviewer", decided_at: "2026-07-18T10:32:00Z", decision_note: "Confirmed." }],
};

describe("review presentation", () => {
  it("separates automated evidence from a locked human decision", async () => {
    const view = render(<main><h1>Review</h1><ReviewDetail projectId={PROJECT_ID} sessionId={SESSION_ID} run={run} /></main>);
    expect(screen.getByText("Automated result")).toBeInTheDocument();
    expect(screen.getByText("Final human decision: accepted")).toBeInTheDocument();
    expect(screen.getByText(/cannot be changed or deleted/)).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Accept finding" })).not.toBeInTheDocument();
    expect(screen.getByText("Why was this finding created?")).toBeInTheDocument();
    expect((await axe(view.container)).violations).toEqual([]);
  });
});
