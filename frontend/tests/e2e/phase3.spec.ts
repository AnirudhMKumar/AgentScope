import { expect, test } from "./fixtures";

test("inspect a deterministic session and its canonical evidence", async ({ page, seededSessions }) => {
  const errors: string[] = [];
  page.on("console", (message) => { if (message.type() === "error") errors.push(message.text()); });
  await page.goto("/");
  const { project_id: projectId, session_id: sessionId } = seededSessions.passing;
  const projectLink = page.locator(
    'a[href="/projects/' + projectId + '/sessions"]',
  ).first();
  await projectLink.click();
  await expect(page.getByRole("heading", { name: "Sessions" })).toBeVisible();
  const sessionLink = page.locator('a[href="/projects/' + projectId + '/sessions/' + sessionId + '"]:visible').first();
  await expect(sessionLink).toBeVisible();
  await sessionLink.click();
  await expect(page.getByRole("heading", { name: /deterministic-(passing|contradiction)-fixture/ })).toBeVisible();
  const events = page.getByTestId("timeline-event");
  await expect(events).toHaveCount(12);
  await expect(events.nth(0)).toHaveAttribute("data-sequence", "1");
  await expect(events.nth(11)).toHaveAttribute("data-sequence", "12");
  await expect(page.getByText("test.run.completed", { exact: true })).toHaveCount(1);
  const first = events.first().getByRole("button");
  await first.click();
  await expect(first).toHaveAttribute("aria-expanded", "true");
  await expect(page.getByRole("region", { name: /Technical details for event 1/ })).toContainText("schema_version");
  for (const futureFeature of ["Findings", "Review", "Benchmark", "Score"]) {
    await expect(page.getByRole("link", { name: futureFeature, exact: true })).toHaveCount(0);
    await expect(page.getByRole("button", { name: futureFeature, exact: true })).toHaveCount(0);
  }
  expect(errors).toEqual([]);
});
