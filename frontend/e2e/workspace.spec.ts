import { test, expect } from "@playwright/test";
import { randomUUID } from "node:crypto";

test("register, plan a project and persist a board move across reload", async ({
  page,
}) => {
  await page.goto("/register");
  await page.getByLabel("Name", { exact: true }).fill("Browser engineer");
  await page
    .getByLabel("Email", { exact: true })
    .fill("browser-" + randomUUID() + "@example.com");
  await page.getByLabel("Password", { exact: true }).fill(randomUUID());
  await page.getByRole("button", { name: "Create account" }).click();
  await page.getByLabel("Workspace name").fill("Browser lab");
  await page.getByRole("button", { name: "Create workspace" }).click();
  await page.getByRole("link", { name: "Overview", exact: true }).click();
  await page.getByRole("link", { name: "Open projects" }).click();
  await page.getByRole("button", { name: "New project" }).click();
  await page.getByLabel("Project name").fill("Release engineering");
  await page.getByLabel("Project key").fill("REL");
  await page.getByRole("button", { name: "Create project" }).click();
  await page.getByRole("link", { name: /Release engineering/ }).click();
  await page.getByRole("button", { name: "New issue" }).click();
  await page.getByLabel("Issue title").fill("Verify the rollout");
  await page
    .locator("select[name=assignee]")
    .selectOption({ label: "Browser engineer" });
  await page.getByRole("button", { name: "Create issue" }).click();
  const move = page.getByLabel("Move REL-1");
  await page.route("**/issues/*/move", async (route) => {
    if (route.request().method() === "POST")
      await route.fulfill({
        status: 503,
        contentType: "application/json",
        body: JSON.stringify({ detail: "Synthetic save failure" }),
      });
    else await route.continue();
  });
  await move.selectOption("in_progress");
  await expect(page.getByRole("alert")).toContainText("Synthetic save failure");
  await expect(move).toHaveValue("todo");
  await page.unroute("**/issues/*/move");
  await move.selectOption("in_progress");
  await expect(move).toBeEnabled();
  await page.reload();
  await expect(move).toHaveValue("in_progress");
  await page.getByRole("button", { name: "New issue" }).click();
  await page.getByLabel("Issue title").fill("Second rollout task");
  await page
    .locator("form")
    .filter({
      has: page.getByRole("button", { name: "Create issue", exact: true }),
    })
    .locator("select[name=status]")
    .selectOption("in_progress");
  await page.getByRole("button", { name: "Create issue" }).click();
  await page.getByRole("button", { name: "Reorder earlier REL-2" }).click();
  const lane = page
    .locator(".lane")
    .filter({ has: page.getByRole("heading", { name: /in progress/i }) });
  await expect(lane.locator(".ticket-title").first()).toHaveText(
    "Second rollout task",
  );
  await page.reload();
  await expect(lane.locator(".ticket-title").first()).toHaveText(
    "Second rollout task",
  );
  await page.getByRole("link", { name: "AI studio", exact: true }).click();
  await page
    .getByLabel("Python source")
    .fill("try:\n    work()\nexcept:\n    pass");
  await page.getByRole("button", { name: "Submit review" }).click();
  await expect(
    page.getByRole("heading", { name: "Name the expected exception" }),
  ).toBeVisible();
  await page.getByRole("button", { name: "Resolve", exact: true }).click();
  await expect(
    page.getByRole("button", { name: "Reopen", exact: true }),
  ).toBeVisible();
  await page.goBack();
  await expect(move).toHaveValue("in_progress");
  await page.setViewportSize({ width: 390, height: 844 });
  await expect(
    page.getByRole("button", { name: "Verify the rollout" }),
  ).toBeVisible();
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth),
  ).toBeLessThanOrEqual(390);
});
