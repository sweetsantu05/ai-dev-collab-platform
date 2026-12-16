import { test, expect } from "@playwright/test";
import { randomUUID } from "node:crypto";
import AxeBuilder from "@axe-core/playwright";

test("guided setup creates a real workspace and project work persists", async ({
  page,
}) => {
  page.on("pageerror", (error) => console.error("Browser page error:", error));
  await page.goto("/register");
  await page.getByLabel("Name", { exact: true }).fill("Browser engineer");
  await page
    .getByLabel("Email", { exact: true })
    .fill("browser-" + randomUUID() + "@example.com");
  await page.getByLabel("Password", { exact: true }).fill(randomUUID());
  await page.getByRole("button", { name: "Create account" }).click();
  await page.getByLabel("Workspace name").fill("Browser lab");
  await page.getByRole("button", { name: "Create workspace" }).click();
  await expect(page).toHaveURL(/\/overview$/);
  await page.getByRole("button", { name: "Skip for now" }).click();
  await page.getByRole("link", { name: "Resume setup" }).click();
  await expect(
    page.getByRole("heading", { name: "Build your workspace, one step at a time" }),
  ).toBeVisible();
  await page.getByLabel("Project name").fill("Release engineering");
  await page.getByLabel("Project key").fill("REL");
  await page.getByRole("button", { name: "Create project" }).click();
  await expect(page.getByRole("heading", { name: "Add your first issue" })).toBeVisible();
  await page.getByLabel("Issue title").fill("Verify the first release");
  await page.getByRole("button", { name: "Create first issue" }).click();
  await page.getByLabel("Email address").fill("teammate-" + randomUUID() + "@example.org");
  await page.getByRole("button", { name: "Send invitation" }).click();
  await expect(page.getByRole("heading", { name: "An invitation was sent" })).toBeVisible();
  await page.getByRole("button", { name: "Connect synthetic sample" }).click();
  await expect(page.getByText(/example\/compass · clearly labeled synthetic sample/)).toBeVisible();
  await page.getByRole("link", { name: "Explore AI studio" }).click();
  await expect(page.getByRole("heading", { name: "AI studio" })).toBeVisible();
  await page.getByRole("link", { name: "Overview", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Make this workspace yours" })).toHaveCount(0);
  await expect(page.getByRole("link", { name: /Release engineering/ })).toBeVisible();
  await expect(page.getByText("Verify the first release")).toBeVisible();
  await expect(page.getByText("No active sprint")).toBeVisible();
  await page.setViewportSize({ width: 390, height: 844 });
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth),
  ).toBeLessThanOrEqual(390);
  await page.screenshot({ path: "/tmp/devcollab-dashboard-mobile.png", fullPage: true });
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.screenshot({ path: "/tmp/devcollab-dashboard.png", fullPage: true });
  await page.getByRole("link", { name: "All projects" }).click();
  await page.getByLabel("Filter projects").fill("REL");
  await expect(page.getByRole("link", { name: /Release engineering/ })).toBeVisible();
  await page.getByLabel("Filter project status").selectOption("active");
  await expect(page.getByRole("link", { name: /Release engineering/ })).toBeVisible();
  await page.getByLabel("Filter project status").selectOption("all");
  await page.getByRole("link", { name: /Release engineering/ }).click();
  await expect(page.getByRole("region", { name: "Project overview" })).toBeVisible();
  expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([]);
  await page.screenshot({ path: "/tmp/devcollab-project-overview.png", fullPage: true });
  await page.setViewportSize({ width: 390, height: 844 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.getByRole("button", { name: "Board", exact: true }).click();
  await page.getByRole("button", { name: "New issue" }).click();
  await page.getByLabel("Issue title").fill("Verify the rollout");
  await page
    .locator("select[name=assignee]")
    .selectOption({ label: "Browser engineer" });
  await page.getByRole("button", { name: "Create issue" }).click();
  const issueOpener = page.getByRole("button", { name: "Verify the rollout", exact: true });
  await issueOpener.click();
  await expect(page.getByRole("dialog", { name: "Issue details" })).toBeVisible();
  await page.screenshot({ path: "/tmp/devcollab-issue-drawer.png" });
  expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([]);
  await expect(page).toHaveURL(/issue=/);
  await page.keyboard.press("Escape");
  await expect(page.getByRole("dialog")).toHaveCount(0);
  await expect(issueOpener).toBeFocused();
  await expect(page).not.toHaveURL(/issue=/);
  const move = page.getByLabel("Move REL-2");
  await page.getByLabel("Filter priority").selectOption("urgent");
  await expect(move).toHaveCount(0);
  await page.getByLabel("Filter priority").selectOption("medium");
  await expect(move).toHaveValue("todo");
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
  await page.getByRole("button", { name: "Reorder earlier REL-3" }).click();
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
