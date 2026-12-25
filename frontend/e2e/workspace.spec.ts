import { test, expect } from "@playwright/test";
import { randomUUID } from "node:crypto";
import AxeBuilder from "@axe-core/playwright";

test("guided setup creates a real workspace and project work persists", async ({
  page,
}) => {
  // The visual pass can reach workspace settings before the final axe and
  // screenshot steps run out of time on a loaded worker.
  test.setTimeout(90_000);
  page.on("pageerror", (error) => console.error("Browser page error:", error));
  await page.goto("/register");
  await page.getByLabel("Name", { exact: true }).fill("Browser engineer");
  await page
    .getByLabel("Email", { exact: true })
    .fill("browser-" + randomUUID() + "@example.com");
  await page.getByLabel("Password", { exact: true }).fill(randomUUID());
  await page.getByRole("button", { name: "Create account" }).click();
  await expect(page.getByRole("heading", { name: "Bring your work together" })).toBeVisible();
  expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([]);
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
  await page.setViewportSize({ width: 768, height: 900 });
  const metrics = page.getByRole("region", { name: "Workspace at a glance" });
  expect(await metrics.evaluate(grid => getComputedStyle(grid).gridTemplateColumns.split(" ").length)).toBe(2);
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
  expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([]);
  const todoLane = page.locator(".lane").filter({ has: page.getByRole("heading", { name: /todo/i }) });
  const collapseTodo = todoLane.locator(".lane-collapse");
  await collapseTodo.click();
  await expect(collapseTodo).toHaveAttribute("aria-expanded", "false");
  await expect(todoLane.locator(".lane-body")).toBeHidden();
  await collapseTodo.click();
  await page.getByRole("button", { name: "Create issue in in progress" }).click();
  const issueCreateForm = page.locator("form").filter({ has: page.getByRole("button", { name: "Create issue", exact: true }) });
  await expect(issueCreateForm.locator("select[name=status]")).toHaveValue("in_progress");
  await page.getByRole("button", { name: "Close form" }).click();
  await page.getByRole("button", { name: "New issue" }).click();
  await expect(issueCreateForm.locator("select[name=status]")).toHaveValue("todo");
  await page.getByLabel("Issue title").fill("Verify the rollout");
  await page
    .locator("select[name=assignee]")
    .selectOption({ label: "Browser engineer" });
  await page.getByRole("button", { name: "Create issue", exact: true }).click();
  await page.screenshot({ path: "/tmp/devcollab-kanban-light-1440.png", fullPage: true });
  await page.getByRole("button", { name: "Switch to dark theme", exact: true }).click();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
  expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([]);
  await page.screenshot({ path: "/tmp/devcollab-kanban-dark-1440.png", fullPage: true });
  const issueOpener = page.getByRole("button", { name: "Verify the rollout", exact: true });
  await issueOpener.click();
  await expect(page.getByRole("dialog", { name: "Issue details" })).toBeVisible();
  const secondIssueUrl = page.url();
  const secondIssueId = new URL(secondIssueUrl).searchParams.get("issue");
  expect(secondIssueId).toBeTruthy();
  const detailForm = page.locator("form").filter({ has: page.getByRole("button", { name: "Save issue", exact: true }) });
  await expect(detailForm.getByRole("group", { name: "Workflow" }).getByLabel("Status")).toBeVisible();
  await expect(detailForm.getByRole("group", { name: "Planning details" }).getByLabel("Sprint")).toBeVisible();
  const description = "# Rollout plan\n\nSafe **markdown** and [docs](https://example.com).\n\n<img src=x onerror=alert(1)>";
  await detailForm.getByRole("textbox", { name: "Description", exact: true }).fill(description);
  await page.getByRole("button", { name: "Preview", exact: true }).click();
  await expect(page.locator(".issue-markdown-preview strong")).toHaveText("markdown");
  await expect(page.locator(".issue-markdown-preview img")).toHaveCount(0);
  await page.getByRole("button", { name: "Write", exact: true }).click();
  await expect(detailForm.getByRole("textbox", { name: "Description", exact: true })).toHaveValue(description);
  const [descriptionSaved] = await Promise.all([
    page.waitForResponse((response) => response.url().endsWith("/issues/" + secondIssueId) && response.request().method() === "PATCH"),
    page.getByRole("button", { name: "Save issue", exact: true }).click(),
  ]);
  expect(descriptionSaved.status()).toBe(200);
  await expect(detailForm.getByRole("textbox", { name: "Description", exact: true })).toHaveValue(description);
  const dependencySelect = page.locator("select[name=depends_on]");
  await dependencySelect.selectOption({ label: "REL-1 · Verify the first release" });
  await page.getByRole("button", { name: "Add dependency", exact: true }).click();
  const linkedIssueButton = page.getByRole("button", { name: /REL-1 Verify the first release/ });
  await expect(linkedIssueButton).toBeVisible();
  await linkedIssueButton.click();
  await expect(page.getByRole("heading", { name: "REL-1", exact: true })).toBeVisible();
  await page.locator("select[name=depends_on]").selectOption({ label: "REL-2 · Verify the rollout" });
  await page.getByRole("button", { name: "Add dependency", exact: true }).click();
  await expect(page.getByRole("alert")).toContainText("cycle");
  await page.goBack();
  await expect(page.getByRole("dialog", { name: "Issue details" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "REL-2", exact: true })).toBeVisible();
  await expect(page.getByRole("alert")).toHaveCount(0);
  const linkedIssue = page.getByRole("button", { name: /REL-1 Verify the first release/ });
  await expect(linkedIssue).toBeVisible();
  const linkedRow = page.locator("li").filter({ has: linkedIssue });
  await linkedRow.getByRole("button", { name: "Remove dependency", exact: true }).click();
  await expect(page.getByText("No dependencies linked.")).toBeVisible();
  await page.screenshot({ path: "/tmp/devcollab-issue-drawer-dark.png" });
  expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([]);
  await page.setViewportSize({ width: 390, height: 844 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
  expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([]);
  await page.screenshot({ path: "/tmp/devcollab-issue-drawer-mobile.png" });
  await page.setViewportSize({ width: 1440, height: 900 });
  await expect(page).toHaveURL(/issue=/);
  await page.keyboard.press("Escape");
  await expect(page.getByRole("dialog")).toHaveCount(0);
  await expect(issueOpener).toBeFocused();
  await expect(page).not.toHaveURL(/issue=/);
  await page.getByRole("button", { name: "Switch to light theme", exact: true }).click();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "light");
  const move = page.getByLabel("Move REL-2");
  await expect(todoLane.locator(".lane-collapse small")).toHaveText("2");
  await expect(page.getByRole("status").filter({ hasText: "matching issues" })).toContainText("2 matching issues");
  await page.getByLabel("Filter priority").selectOption("urgent");
  await expect(move).toHaveCount(0);
  await expect(todoLane.locator(".lane-collapse small")).toHaveText("0");
  await expect(page.getByRole("status").filter({ hasText: "matching issues" })).toContainText("0 matching issues");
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
  const firstTicket = page.locator(".ticket").filter({ hasText: "Verify the first release" });
  const backlogLane = page.locator(".lane").filter({ has: page.getByRole("heading", { name: /backlog/i }) });
  await firstTicket.dragTo(backlogLane, { steps: 8 });
  await expect(page.getByLabel("Move REL-1")).toHaveValue("backlog");
  await page.reload();
  await expect(page.getByLabel("Move REL-1")).toHaveValue("backlog");
  await page.getByRole("button", { name: "New issue" }).click();
  await page.getByLabel("Issue title").fill("Second rollout task");
  await page
    .locator("form")
    .filter({
      has: page.getByRole("button", { name: "Create issue", exact: true }),
    })
    .locator("select[name=status]")
    .selectOption("in_progress");
  await page.getByRole("button", { name: "Create issue", exact: true }).click();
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
  await page.getByRole("button", { name: "Prepare issue draft" }).click();
  await expect(page.getByLabel("Draft issue title")).toHaveValue("Name the expected exception");
  await expect(page.getByLabel("Draft issue description")).toHaveValue(/Observed evidence:/);
  await page.getByLabel("Draft project").selectOption({ label: "Release engineering" });
  await page.getByRole("button", { name: "Preview issue", exact: true }).click();
  await expect(page.getByRole("region", { name: "Issue draft preview" })).toBeVisible();
  await page.screenshot({ path: "/tmp/devcollab-review-finding-draft.png" });
  await page.getByRole("button", { name: "Discard preview" }).click();
  await expect(page.getByRole("region", { name: "Issue draft preview" })).toHaveCount(0);
  await page.getByRole("button", { name: "Resolve", exact: true }).click();
  await expect(
    page.getByRole("button", { name: "Reopen", exact: true }),
  ).toBeVisible();
  await expect(
    page.getByRole("heading", { name: "Review history" }),
  ).toBeVisible();
  await expect(page.locator(".review-history-item")).toHaveAttribute(
    "aria-pressed",
    "true",
  );
  await page.locator(".review-workspace").screenshot({
    path: "/tmp/devcollab-review-workspace-light.png",
  });
  expect(
    (await new AxeBuilder({ page }).include(".review-workspace").analyze())
      .violations,
  ).toEqual([]);
  await page
    .getByRole("button", { name: "Switch to dark theme", exact: true })
    .click();
  await page.setViewportSize({ width: 390, height: 844 });
  await page
    .locator(".review-history-item")
    .evaluate((item) => item.scrollIntoView({ block: "center" }));
  await page.screenshot({
    path: "/tmp/devcollab-review-workspace-dark-mobile.png",
  });
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth),
  ).toBeLessThanOrEqual(390);
  expect(
    (await new AxeBuilder({ page }).include(".review-workspace").analyze())
      .violations,
  ).toEqual([]);
  await page.goBack();
  await expect(move).toHaveValue("in_progress");
  await page.setViewportSize({ width: 390, height: 844 });
  await expect(
    page.getByRole("button", { name: "Verify the rollout" }),
  ).toBeVisible();
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth),
  ).toBeLessThanOrEqual(390);
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.getByRole("button", { name: "Switch to light theme", exact: true }).click();
  await page.goto("/workspaces");
  const workspaceDetails = page.getByRole("region", { name: "Current workspace details" });
  await expect(workspaceDetails.getByRole("heading", { name: "Browser lab", exact: true })).toBeVisible();
  expect((await new AxeBuilder({ page }).include(".workspace-management").analyze()).violations).toEqual([]);
  await page.screenshot({ path: "/tmp/devcollab-workspace-settings-light-1440.png", fullPage: true });
  await workspaceDetails.getByLabel("Workspace name", { exact: true }).fill("Browser lab updated");
  await workspaceDetails.getByRole("button", { name: "Save workspace name", exact: true }).click();
  await expect(workspaceDetails.getByRole("status").filter({ hasText: "Saved." })).toBeVisible();
  await expect(workspaceDetails.getByRole("heading", { name: "Browser lab updated", exact: true })).toBeVisible();
  await page.getByRole("button", { name: "Appearance settings", exact: true }).click();
  await page.getByRole("button", { name: "Dark", exact: true }).click();
  await page.keyboard.press("Escape");
  await page.setViewportSize({ width: 390, height: 844 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
  expect((await new AxeBuilder({ page }).include(".workspace-management").analyze()).violations).toEqual([]);
  await page.screenshot({ path: "/tmp/devcollab-workspace-settings-dark-mobile-390.png", fullPage: true });
});
