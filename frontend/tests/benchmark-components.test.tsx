import { render, screen } from "@testing-library/react";
import { axe } from "jest-axe";
import { describe, expect, it, vi } from "vitest";
import { BenchmarkDetail } from "@/components/benchmarks/benchmark-detail";
import { BenchmarkPanel } from "@/components/benchmarks/benchmark-panel";
import { PROJECT_ID, SESSION_ID } from "./fixtures";
import { benchmarkRun } from "./benchmark-fixtures";

vi.mock("@/app/projects/[projectId]/sessions/[sessionId]/benchmarks/actions", () => ({
  startBenchmarkAction: vi.fn(),
}));

describe("benchmark presentation", () => {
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
});
