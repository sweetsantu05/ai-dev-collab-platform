import { test, expect } from "@playwright/test";
import { randomUUID } from "node:crypto";
import AxeBuilder from "@axe-core/playwright";
test("sprint creation assignment progress and completion preserve unfinished work", async ({
  page,
  browser,
}) => {
  // The same workflow now verifies a second authenticated touch context.
  test.setTimeout(90_000);
  const response = await page.request.post("/api/v1/auth/register", {
    data: {
      name: "Sprint engineer",
      email: "sprints-" + randomUUID() + "@example.org",
      password: randomUUID(),
    },
  });
  expect(response.status()).toBe(201);
  const account = await response.json(),
    headers = { Authorization: "Bearer " + account.access_token };
  const workspace = await (
    await page.request.post("/api/v1/workspaces", {
      headers,
      data: { name: "Sprint acceptance" },
    })
  ).json();
  const project = await (
    await page.request.post(
      "/api/v1/workspaces/" + workspace.id + "/projects",
      { headers, data: { name: "Sprint release", key: "SPR" } },
    )
  ).json();
  const root = "/api/v1/workspaces/" + workspace.id + "/projects/" + project.id;
  const issues = [];
  for (const title of ["Finished scope", "Unfinished scope"])
    issues.push(
      await (
        await page.request.post(root + "/issues", { headers, data: { title, status: "backlog" } })
      ).json(),
    );
  await page.goto("/projects/" + project.id + "?tab=Sprints");
  await page.getByLabel("Sprint name").fill("Release iteration");
  await page
    .locator("form")
    .filter({
      has: page.getByRole("button", { name: "Create sprint", exact: true }),
    })
    .getByLabel("Start date", { exact: true })
    .fill("2026-12-11");
  const endDate = page
    .locator("form")
    .filter({
      has: page.getByRole("button", { name: "Create sprint", exact: true }),
    })
    .getByLabel("End date", { exact: true })
  await expect(endDate).toHaveAttribute("min", "2026-12-11");
  await endDate.fill("2026-12-10");
  expect(await endDate.evaluate((input: HTMLInputElement) => input.validity.rangeUnderflow)).toBe(true);
  await endDate.fill("2026-12-18");
  await page
    .getByLabel("Sprint goal")
    .fill("Verify stored progress and safe completion");
  await page
    .getByRole("button", { name: "Create sprint", exact: true })
    .click();
  await expect(
    page.getByRole("heading", { name: "Release iteration", exact: true }),
  ).toBeVisible();
  const sprint = (
    await (await page.request.get(root + "/sprints", { headers })).json()
  )[0];
  await page.getByLabel(`Assign ${issues[0].identifier} to sprint`).selectOption(sprint.id);
  await expect(page.getByLabel(`Move ${issues[0].identifier} to sprint`)).toHaveValue(sprint.id);
  for (let i = 0; i < issues.length; i++) {
    await page.goto("/projects/" + project.id + "?issue=" + issues[i].id);
    const issueForm=page.locator("form").filter({has:page.getByRole("button",{name:"Save issue",exact:true})});
    await issueForm.locator("select[name=sprint]").selectOption(sprint.id);
    await issueForm.locator("input[name=estimate]").fill(String(i === 0 ? 3 : 5));
    await issueForm
      .locator("select[name=status]")
      .selectOption(i === 0 ? "done" : "in_progress");
    const [saved] = await Promise.all([
      page.waitForResponse(
        (r) =>
          r.url().endsWith("/issues/" + issues[i].id) &&
          r.request().method() === "PATCH",
      ),
      page.getByRole("button", { name: "Save issue", exact: true }).click(),
    ]);
    expect(saved.status()).toBe(200);
  }
  await page.goto("/projects/" + project.id + "?tab=Sprints");
  await page.getByRole("button", { name: "Start sprint", exact: true }).click();
  await expect(
    page.getByRole("button", { name: "Complete sprint", exact: true }),
  ).toBeVisible();
  const progress = page.getByRole("region", {
    name: "Release iteration progress",
  });
  await expect(progress).toContainText("1 of 2 issues completed");
  await expect(progress).toContainText("3 of 8 estimate points completed");
  expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([]);
  await page.locator(".sprint-card").screenshot({ path: "/tmp/devcollab-sprint-planning-light-1440.png" });
  const [completed] = await Promise.all([
    page.waitForResponse(response =>
      response.url().endsWith("/sprints/" + sprint.id) &&
      response.request().method() === "PATCH"
    ),
    page.getByRole("button", { name: "Complete sprint", exact: true }).click(),
  ]);
  expect(completed.status()).toBe(200);
  await expect(
    page.getByRole("button", { name: "Complete sprint", exact: true }),
  ).toHaveCount(0);
  const unfinished = await (
    await page.request.get(root + "/issues/" + issues[1].id, { headers })
  ).json();
  expect(unfinished.status).toBe("backlog");
  expect(unfinished.sprint_id).toBeNull();
  const finished = await (
    await page.request.get(root + "/issues/" + issues[0].id, { headers })
  ).json();
  expect(finished.status).toBe("done");
  expect(finished.sprint_id).toBe(sprint.id);
  expect(
    (
      await page.request.patch(root + "/sprints/" + sprint.id, {
        headers,
        data: { status: "completed" },
      })
    ).status(),
  ).toBe(409);
  await page.reload();
  await expect(progress).toContainText("1 of 1 issues completed");
  await page.setViewportSize({ width: 390, height: 844 });
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth),
  ).toBeLessThanOrEqual(390);
  const touch = await browser.newContext({
    baseURL: new URL(page.url()).origin,
    storageState: await page.context().storageState(),
    viewport: { width: 390, height: 844 },
    isMobile: true,
    hasTouch: true,
  });
  try {
    const mobile = await touch.newPage();
    await mobile.goto("/projects/" + project.id + "?tab=Board");
    const board = mobile.getByRole("region", { name: "Kanban board" });
    await expect(board).toBeVisible();
    expect(await mobile.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
    const statusControl = mobile.getByLabel("Move " + issues[1].identifier);
    await statusControl.focus();
    const dockClearance = await statusControl.evaluate((control) => ({
      controlBottom: control.getBoundingClientRect().bottom,
      dockTop: document.querySelector(".mobile-dock")!.getBoundingClientRect().top,
    }));
    expect(dockClearance.controlBottom).toBeLessThanOrEqual(dockClearance.dockTop);
    await statusControl.tap();
    await statusControl.selectOption("todo");
    await expect(statusControl).toHaveValue("todo");
    await mobile.reload();
    await expect(mobile.getByLabel("Move " + issues[1].identifier)).toHaveValue("todo");
    expect((await new AxeBuilder({ page: mobile }).include(".board-premium").analyze()).violations).toEqual([]);
    await mobile.getByRole("button", { name: "Unfinished scope", exact: true }).tap();
    await expect(mobile.getByRole("dialog", { name: "Issue details" })).toBeVisible();
    const moved = await (await mobile.request.get(root + "/issues/" + issues[1].id, { headers })).json();
    expect(moved.status).toBe("todo");
  } finally {
    await touch.close();
  }
});
