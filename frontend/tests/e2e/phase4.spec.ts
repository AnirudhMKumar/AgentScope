import { expect, test } from "@playwright/test";

test("review contradiction evidence and lock one human decision", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("link", { name: "Sessions" }).first().click();
  const contradiction = page.getByRole("link", { name: /deterministic-contradiction-fixture/ }).first();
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
    await page.getByRole("button", { name: "Accept finding" }).click();
  }
  await expect(page.getByText("Final human decision: accepted")).toBeVisible();
  await expect(page.getByText(/locked and cannot be changed or deleted/)).toBeVisible();
});
