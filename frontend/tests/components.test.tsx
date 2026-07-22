import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { axe } from "jest-axe";
import { describe, expect, it } from "vitest";
import { ProjectChooser } from "@/components/projects/project-chooser";
import { SessionList } from "@/components/sessions/session-list";
import { SessionSummaryView } from "@/components/sessions/session-summary";
import { EventTimeline } from "@/components/timeline/event-timeline";
import { EmptyState, ErrorState, PageSkeleton } from "@/components/ui/states";
import { event, project, PROJECT_ID, session } from "./fixtures";

describe("Phase 3 components", () => {
  it("renders the compact project chooser accessibly", async () => {
    const view = render(<main><h1>Projects</h1><ProjectChooser projects={[project]} /></main>);
    expect(screen.getByRole("link", { name: "Sessions" })).toHaveAttribute("href", `/projects/${PROJECT_ID}/sessions`);
    expect((await axe(view.container)).violations).toEqual([]);
  });
  it("renders semantic desktop and complete mobile session presentations", async () => {
    const view = render(<main><h1>Sessions</h1><SessionList projectId={PROJECT_ID} sessions={[session]} /></main>);
    expect(screen.getByRole("table")).toBeInTheDocument();
    expect(screen.getAllByText("deterministic-passing-fixture")).toHaveLength(2);
    expect(screen.getAllByText("XYZ 2.00000000")).toHaveLength(2);
    expect(screen.getAllByText("succeeded").length).toBeGreaterThan(0);
    expect((await axe(view.container)).violations).toEqual([]);
  });
  it("renders the authoritative summary including missing values", () => {
    render(<SessionSummaryView session={{ ...session, summary: { ...session.summary, ended_at: null, duration_ms: null } }} />);
    expect(screen.getByText("Input tokens")).toBeInTheDocument();
    expect(screen.getAllByText("—").length).toBeGreaterThanOrEqual(2);
  });
  it("preserves API timeline order when timestamps are not sorted", () => {
    const events = [event(10, "2026-07-18T10:00:01Z"), event(20, "2026-07-18T09:00:01Z", "message.sent")];
    render(<EventTimeline events={events} />);
    expect(screen.getAllByTestId("timeline-event").map((row) => row.dataset.sequence)).toEqual(["10", "20"]);
  });
  it("expands technical evidence with native keyboard controls", async () => {
    const user = userEvent.setup();
    render(<EventTimeline events={[event(8, "2026-07-18T10:00:01Z")]} />);
    const button = screen.getByRole("button", { name: /Test Run Completed/i });
    expect(button).toHaveAttribute("aria-expanded", "false");
    button.focus();
    await user.keyboard("{Enter}");
    expect(button).toHaveAttribute("aria-expanded", "true");
    expect(screen.getByRole("region", { name: /Technical details/ })).toHaveTextContent("extra_future_field");
    await user.keyboard(" ");
    expect(button).toHaveAttribute("aria-expanded", "false");
  });
  it("renders timeline without obvious accessibility violations", async () => {
    const view = render(<main><h1>Evidence</h1><EventTimeline events={[event(8, "2026-07-18T10:00:01Z")]} /></main>);
    expect((await axe(view.container)).violations).toEqual([]);
  });
  it("renders loading, empty, and safe error states", () => {
    const { rerender } = render(<PageSkeleton rows={2} />);
    expect(screen.getByLabelText("Loading content")).toHaveAttribute("aria-busy", "true");
    rerender(<EmptyState title="No sessions">None stored.</EmptyState>);
    expect(screen.getByRole("heading", { name: "No sessions" })).toBeInTheDocument();
    rerender(<ErrorState message="Backend unavailable" />);
    expect(within(screen.getByRole("alert")).getByText("Backend unavailable")).toBeInTheDocument();
  });
});
