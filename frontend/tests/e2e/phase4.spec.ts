import { expect, test } from "./fixtures";

test("review contradiction evidence and lock one human decision", async ({ page, seededSessions }) => {
  const { project_id: projectId, session_id: sessionId } =
    seededSessions.contradiction;
  await page.goto("/");
  await page.locator('a[href="/projects/' + projectId + '/sessions"]').first().click();
  const contradiction = page.locator(
    'a[href="/projects/' + projectId + '/sessions/' + sessionId + '"]:visible',
  ).first();
  await expect(contradiction).toBeVisible();
  await contradiction.click();
  await expect(page.getByRole("heading", { name: "Claim consistency" })).toBeVisible();
  await page.getByRole("button", { name: /Run deterministic review|Open deterministic review/ }).click();
  await expect(page.getByRole("heading", { name: "Test-passing claim contradicts recorded evidence" })).toBeVisible();
  await page.getByText("Why was this finding created?").click();
  await expect(page.getByText("claim_event")).toBeVisible();
  const reviewer = page.getByLabel("Reviewer identifier");
  if (await reviewer.isVisible().catch(() => false)) {
    await reviewer.fill("phase4-browser-reviewer");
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
  }
  await page.reload();
  await expect(page.getByText("Final human decision: accepted")).toBeVisible();
  await expect(page.getByText(/locked and cannot be changed or deleted/)).toBeVisible();
  await expect(page.getByRole("button", { name: "Accept finding" })).toHaveCount(0);
  await expect(page.getByRole("button", { name: "Reject finding" })).toHaveCount(0);
});
