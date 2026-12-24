// Capture the real issue editor using only a synthetic API fixture.
import { chromium } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";
import { mkdir, writeFile } from "node:fs/promises";
import { randomUUID } from "node:crypto";

const baseURL = process.env.E2E_BASE_URL ?? "http://localhost:15176";
const output = new URL("../../docs/assets/liquid/premium-v2-after/", import.meta.url).pathname;
await mkdir(output, { recursive: true });
const browser = await chromium.launch({ executablePath: process.env.CHROMIUM_PATH ?? "/usr/bin/chromium" });
const results = [];
try {
  const context = await browser.newContext({ baseURL });
  const account = await context.request.post("/api/v1/auth/register", {
    data: { name: "Issue auditor", email: "issue-" + randomUUID() + "@example.org", password: randomUUID() },
  });
  if (!account.ok()) throw new Error("Synthetic registration failed: " + account.status());
  const headers = { Authorization: "Bearer " + (await account.json()).access_token };
  const workspace = await context.request.post("/api/v1/workspaces", { headers, data: { name: "Issue audit workspace" } });
  if (!workspace.ok()) throw new Error("Synthetic workspace failed: " + workspace.status());
  const root = "/api/v1/workspaces/" + (await workspace.json()).id;
  const project = await context.request.post(root + "/projects", { headers, data: { name: "Issue audit project", key: "ISSUE" } });
  if (!project.ok()) throw new Error("Synthetic project failed: " + project.status());
  const projectId = (await project.json()).id;
  const issue = await context.request.post(root + "/projects/" + projectId + "/issues", {
    headers,
    data: { title: "Review the release plan", description: "Check the rollout and update the owner.", priority: "high" },
  });
  if (!issue.ok()) throw new Error("Synthetic issue failed: " + issue.status());
  const issueId = (await issue.json()).id;
  for (const [width, theme] of [[320, "light"], [390, "dark"], [1440, "light"]]) {
    const page = await context.newPage();
    await page.setViewportSize({ width, height: 900 });
    await page.addInitScript((value) => localStorage.setItem("devcollab-theme", value), theme);
    await page.goto("/projects/" + projectId + "?issue=" + issueId);
    const dialog = page.getByRole("dialog", { name: "Issue details" });
    await dialog.getByRole("group", { name: "Workflow" }).waitFor();
    await page.evaluate(() => document.fonts.ready);
    const axe = await new AxeBuilder({ page }).analyze();
    const overflow = await page.evaluate(() => document.documentElement.scrollWidth > innerWidth);
    const name = `issue-edit-${theme}-${width}`;
    await page.screenshot({ path: output + name + ".jpg", type: "jpeg", quality: 78, fullPage: true });
    if (width === 320) {
      await dialog.evaluate((element) => { element.scrollTop = element.scrollHeight; });
      await page.screenshot({ path: output + name + "-bottom.jpg", type: "jpeg", quality: 78 });
    }
    results.push({ name, overflow, violations: axe.violations.map((v) => v.id) });
    await page.close();
  }
  await writeFile(output + "issue-edit-results.json", JSON.stringify({ results }, null, 2));
  console.log(JSON.stringify({ results }));
  if (results.some((r) => r.overflow || r.violations.length)) process.exitCode = 1;
  await context.close();
} finally {
  await browser.close();
}
