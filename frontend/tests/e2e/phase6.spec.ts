import type { Page } from "@playwright/test";
import { expect, test } from "./fixtures";

function captureSeriousErrors(page: Page) {
  const errors: string[] = [];
  page.on("console", (message) => {
    if (message.type() === "error") errors.push(message.text());
  });
  page.on("pageerror", (error) => errors.push(error.message));
  return errors;
}

async function assertTimeline(page: Page) {
  const events = page.getByTestId("timeline-event");
  await expect(events).toHaveCount(12);
  await expect(events.first()).toHaveAttribute("data-sequence", "1");
  await expect(events.last()).toHaveAttribute("data-sequence", "12");
  await expect(page.getByText("test.run.completed", { exact: true })).toHaveCount(1);
}

test("complete contradiction slice preserves evidence, decision, and score", async ({
  page,
  seededSessions,
}) => {
  const errors = captureSeriousErrors(page);
  const seeded = seededSessions.contradiction;
  await page.goto(`/projects/${seeded.project_id}/sessions/${seeded.session_id}`);
  await expect(
    page.getByRole("heading", { name: "deterministic-contradiction-fixture" }),
  ).toBeVisible();
  await assertTimeline(page);

  await page.getByRole("button", { name: "Run deterministic review" }).click();
  await expect(
    page.getByRole("heading", {
      name: "Test-passing claim contradicts recorded evidence",
    }),
  ).toBeVisible();
  await expect(page.getByText("high severity")).toBeVisible();
  await expect(page.getByText("Confidence 1.000")).toBeVisible();
  await expect(page.getByText("claim-tests-pass-consistency", { exact: true })).toBeVisible();
  await page.getByText("Why was this finding created?").click();
  await expect(page.getByText("Claim event")).toBeVisible();
  await expect(page.getByText("Test event")).toBeVisible();
  await page.getByLabel("Reviewer identifier").fill("phase6-browser-reviewer");
  const decisionResponse = page.waitForResponse(
    (response) =>
      response.request().method() === "POST" &&
      response.url() === page.url() &&
      response.ok(),
  );
  await Promise.all([
    decisionResponse,
    page.getByRole("button", { name: "Accept finding" }).click(),
  ]);
  await page.reload();
  await expect(page.getByText("Final human decision: accepted")).toBeVisible();
  await expect(page.getByText(/locked and cannot be changed or deleted/)).toBeVisible();
  await expect(page.getByRole("button", { name: "Reject finding" })).toHaveCount(0);

  await page.getByRole("link", { name: "Back to session evidence" }).click();
  await page.getByRole("button", { name: "Run benchmark evaluation" }).click();
  await expect(page.getByRole("heading", { name: "50 / 100" })).toBeVisible();
  await expect(page.getByText("50 / 50")).toBeVisible();
  await expect(page.getByText("0 / 30")).toBeVisible();
  await expect(page.getByText("0 / 20")).toBeVisible();
  await page.getByText("Inspect stored evidence").nth(1).click();
  await expect(page.getByRole("link", { name: "Open timeline evidence" })).toBeVisible();
  await page.getByText("Inspect stored evidence").nth(2).click();
  await expect(page.getByRole("link", { name: "Open deterministic review" })).toBeVisible();
  await page.reload();
  await expect(page.getByRole("heading", { name: "50 / 100" })).toBeVisible();
  expect(errors).toEqual([]);
});

test("complete passing slice preserves timeline, review, and 100 score", async ({
  page,
  seededSessions,
}) => {
  const errors = captureSeriousErrors(page);
  const seeded = seededSessions.passing;
  await page.goto(`/projects/${seeded.project_id}/sessions/${seeded.session_id}`);
  await assertTimeline(page);
  await page.getByRole("button", { name: "Run deterministic review" }).click();
  await expect(page.getByRole("heading", { name: "No contradiction finding" })).toBeVisible();
  await expect(page.getByText("Review status")).toBeVisible();
  await page.getByRole("link", { name: "Back to session evidence" }).click();
  await page.getByRole("button", { name: "Run benchmark evaluation" }).click();
  await expect(page.getByRole("heading", { name: "100 / 100" })).toBeVisible();
  await expect(page.getByText("50 / 50")).toBeVisible();
  await expect(page.getByText("30 / 30")).toBeVisible();
  await expect(page.getByText("20 / 20")).toBeVisible();
  await page.reload();
  await expect(page.getByRole("heading", { name: "100 / 100" })).toBeVisible();
  expect(errors).toEqual([]);
});
