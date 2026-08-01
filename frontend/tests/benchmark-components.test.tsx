import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { axe } from "jest-axe";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { BenchmarkDetail } from "@/components/benchmarks/benchmark-detail";
import { BenchmarkPanel } from "@/components/benchmarks/benchmark-panel";
import { PROJECT_ID, SESSION_ID } from "./fixtures";
import { benchmarkRun } from "./benchmark-fixtures";

const mocks = vi.hoisted(() => ({ action: vi.fn(), push: vi.fn() }));

vi.mock("@/app/projects/[projectId]/sessions/[sessionId]/benchmarks/actions", () => ({
  startBenchmarkAction: mocks.action,
}));
vi.mock("next/navigation", () => ({ useRouter: () => ({ push: mocks.push }) }));

function eligiblePanel() {
  return render(
    <BenchmarkPanel
      projectId={PROJECT_ID}
      sessionId={SESSION_ID}
      sessionStatus="succeeded"
      reviewReady
      runs={[]}
    />,
  );
}

describe("benchmark presentation", () => {
  beforeEach(() => {
    mocks.action.mockReset();
    mocks.push.mockReset();
  });

  it("renders stored totals, components, versions, and evidence accessibly", async () => {
    const view = render(
      <main>
        <h1>Benchmark</h1>
        <BenchmarkDetail projectId={PROJECT_ID} sessionId={SESSION_ID} run={benchmarkRun} />
      </main>,
    );
    expect(screen.getByRole("heading", { name: /73/ })).toBeInTheDocument();
    expect(screen.getByText("50 / 50")).toBeInTheDocument();
    expect(screen.getByText("30 / 30")).toBeInTheDocument();
    expect(screen.getByText("20 / 20")).toBeInTheDocument();
    expect(screen.getByText("mvp-session-score-v1")).toBeInTheDocument();
    expect(
      screen.getByText("Agreement between structured test claims and recorded test evidence"),
    ).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Open timeline evidence" })).toHaveAttribute(
      "href",
      expect.stringContaining("#event-"),
    );
    expect(screen.getByRole("link", { name: "Open deterministic review" })).toBeInTheDocument();
    expect((await axe(view.container)).violations).toEqual([]);
  });

  it("shows explicit ineligible states and does not enable evaluation", () => {
    const { rerender } = render(
      <BenchmarkPanel
        projectId={PROJECT_ID}
        sessionId={SESSION_ID}
        sessionStatus="running"
        reviewReady={false}
        runs={[]}
      />,
    );
    expect(screen.getByText(/terminal state/)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Run benchmark evaluation" })).toBeDisabled();
    rerender(
      <BenchmarkPanel
        projectId={PROJECT_ID}
        sessionId={SESSION_ID}
        sessionStatus="succeeded"
        reviewReady={false}
        runs={[]}
      />,
    );
    expect(screen.getByText(/Complete the deterministic/)).toBeInTheDocument();
  });

  it.each([
    [
      "benchmark_review_required",
      "The approved deterministic review must run before benchmarking.",
    ],
    ["session_not_benchmarkable", "Only a terminal session can be benchmarked."],
    [
      "benchmark_test_evidence_ambiguous",
      "The MVP benchmark requires at most one test.run.completed event.",
    ],
  ])("renders the typed %s action failure accessibly", async (code, message) => {
    const user = userEvent.setup();
    mocks.action.mockResolvedValue({ ok: false, code, message, status: 409 });
    const view = eligiblePanel();

    await user.click(screen.getByRole("button", { name: "Run benchmark evaluation" }));

    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent(message);
    expect(alert).toHaveAttribute("data-error-code", code);
    expect(mocks.push).not.toHaveBeenCalled();
    expect(screen.queryByText(/\/ 100/)).not.toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Run benchmark evaluation" })).toBeEnabled();
    expect((await axe(view.container)).violations).toEqual([]);
  });

  it("allows a failed action to be retried and navigates after later success", async () => {
    const user = userEvent.setup();
    mocks.action
      .mockResolvedValueOnce({
        ok: false,
        code: "benchmark_review_required",
        message: "The approved deterministic review must run before benchmarking.",
        status: 409,
      })
      .mockResolvedValueOnce({ ok: true, runId: benchmarkRun.id });
    eligiblePanel();
    const button = screen.getByRole("button", { name: "Run benchmark evaluation" });

    await user.click(button);
    expect(await screen.findByRole("alert")).toBeInTheDocument();
    await user.click(button);

    await waitFor(() =>
      expect(mocks.push).toHaveBeenCalledWith(
        `/projects/${PROJECT_ID}/sessions/${SESSION_ID}/benchmarks/${benchmarkRun.id}`,
      ),
    );
    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
  });

  it("disables duplicate submissions while evaluation is pending", async () => {
    const user = userEvent.setup();
    let resolveAction: ((value: { ok: true; runId: string }) => void) | undefined;
    mocks.action.mockImplementation(
      () =>
        new Promise((resolve) => {
          resolveAction = resolve;
        }),
    );
    eligiblePanel();

    await user.click(screen.getByRole("button", { name: "Run benchmark evaluation" }));
    expect(screen.getByRole("button", { name: "Evaluating benchmark…" })).toBeDisabled();
    resolveAction?.({ ok: true, runId: benchmarkRun.id });
    await waitFor(() => expect(mocks.push).toHaveBeenCalled());
  });});
