import type { Page } from "@playwright/test";
import { expect, test } from "./fixtures";

async function openSession(page: Page, projectId: string, sessionId: string) {
  await page.goto(`/projects/${projectId}/sessions/${sessionId}`);
  await expect(page.getByRole("heading", { name: "Benchmark score" })).toBeVisible();
}

async function ensureReview(page: Page) {
  const benchmark = page.getByRole("button", { name: "Run benchmark evaluation" });
  if (await benchmark.isDisabled()) {
    await page.getByRole("button", { name: "Run deterministic review" }).click();
    await expect(page.getByText("Review status")).toBeVisible();
    await page.getByRole("link", { name: "Back to session evidence" }).click();
  }
  await expect(benchmark).toBeEnabled();
}

test("passing session produces a stored 100-point score", async ({ page, seededSessions }) => {
  const passing = seededSessions.passing;
  await openSession(page, passing.project_id, passing.session_id);
  await ensureReview(page);
  await page.getByRole("button", { name: "Run benchmark evaluation" }).click();
  await expect(page.getByRole("heading", { name: /100/ })).toBeVisible();
  await expect(page.getByText("50 / 50")).toBeVisible();
  await expect(page.getByText("30 / 30")).toBeVisible();
  await expect(page.getByText("20 / 20")).toBeVisible();
  await expect(
    page.getByRole("region", { name: "100 / 100" }).getByText("mvp-session-score-v1"),
  ).toBeVisible();
  await page.reload();
  await expect(page.getByRole("heading", { name: /100/ })).toBeVisible();
  await page.getByText("Inspect stored evidence").nth(1).click();
  await expect(page.getByRole("link", { name: "Open timeline evidence" })).toBeVisible();
});

test("contradiction session produces a stored 50-point score and review link", async ({
  page,
  seededSessions,
}) => {
  const contradiction = seededSessions.contradiction;
  await openSession(page, contradiction.project_id, contradiction.session_id);
  await ensureReview(page);
  await page.getByRole("button", { name: "Run benchmark evaluation" }).click();
  await expect(page.getByRole("heading", { name: "50 / 100" })).toBeVisible();
  await expect(page.getByText("30 / 30")).toHaveCount(0);
  await expect(page.getByText("0 / 30")).toBeVisible();
  await expect(page.getByText("0 / 20")).toBeVisible();
  await page.getByText("Inspect stored evidence").nth(2).click();
  await page.getByRole("link", { name: "Open deterministic review" }).click();
  await expect(
    page.getByRole("heading", { name: "Test-passing claim contradicts recorded evidence" }),
  ).toBeVisible();
});
