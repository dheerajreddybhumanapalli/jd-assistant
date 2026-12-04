import { expect, test } from "@playwright/test";

test("draft, level and post a job description", async ({ page }) => {
  await page.goto("/");

  await page.getByLabel("Job title").fill("Senior Backend Engineer");
  await page.getByLabel("Location").fill("Remote (US)");
  await page.getByLabel("Must-haves").fill("Python\nPostgreSQL\nREST APIs");
  await page.getByLabel("Raw responsibilities").fill("Own the billing service.");
  await page.getByRole("button", { name: "Create draft" }).click();

  await expect(page.getByRole("heading", { name: "Senior Backend Engineer" })).toBeVisible();

  await page.getByRole("button", { name: "Generate draft" }).click();
  await expect(page.getByText("Fake summary for")).toBeVisible();
  await expect(page.getByRole("heading", { name: "Responsibilities" })).toBeVisible();

  await page.getByRole("button", { name: "Level for role family" }).click();
  await expect(page.getByText("Level L3")).toBeVisible();

  await page.getByRole("button", { name: "Post to ATS" }).click();
  await expect(page.getByText(/Posted as MOCK-/)).toBeVisible();

  const download = page.waitForEvent("download");
  await page.getByRole("link", { name: "Download markdown" }).click();
  expect((await download).suggestedFilename()).toBe("senior-backend-engineer.md");
});