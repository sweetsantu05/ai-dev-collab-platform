// Capture representative state variants with synthetic accounts and API responses.
import { chromium } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";
import { mkdir, writeFile } from "node:fs/promises";
import { randomUUID } from "node:crypto";

const baseURL = process.env.E2E_BASE_URL ?? "http://localhost:15176";
const phase = process.env.AUDIT_PHASE;
if (phase !== "before" && phase !== "after")
  throw new Error(
    "Set AUDIT_PHASE=before or AUDIT_PHASE=after before capturing states.",
  );
const output = new URL(
  "../../docs/assets/liquid/premium-v2-" + phase + "/",
  import.meta.url,
).pathname;
await mkdir(output, { recursive: true });
const browser = await chromium.launch({
  executablePath: process.env.CHROMIUM_PATH ?? "/usr/bin/chromium",
});
const results = [];
async function capture(page, name) {
  await page.evaluate(() => document.fonts.ready);
  const axe = await new AxeBuilder({ page }).analyze();
  const overflow = await page.evaluate(
    () => document.documentElement.scrollWidth > innerWidth,
  );
  await page.screenshot({
    path: output + name + ".jpg",
    type: "jpeg",
    quality: 78,
    fullPage: true,
  });
  results.push({
    name,
    observedPath: new URL(page.url()).pathname,
    overflow,
    violations: axe.violations.map((v) => ({
      id: v.id,
      nodes: v.nodes.map((n) => n.target),
    })),
  });
}
try {
  const active = await browser.newContext({
    baseURL,
    viewport: { width: 390, height: 900 },
  });
  const owner = await active.request.post("/api/v1/auth/register", {
    data: {
      name: "State auditor",
      email: "state-" + randomUUID() + "@example.org",
      password: randomUUID(),
    },
  });
  if (!owner.ok())
    throw new Error("Synthetic state registration failed: " + owner.status());
  const authorization = {
    Authorization: "Bearer " + (await owner.json()).access_token,
  };
  const workspace = await active.request.post("/api/v1/workspaces", {
    headers: authorization,
    data: { name: "State audit workspace" },
  });
  if (!workspace.ok())
    throw new Error("Synthetic state workspace failed: " + workspace.status());
  const project = await active.request.post(
    "/api/v1/workspaces/" + (await workspace.json()).id + "/projects",
    {
      headers: authorization,
      data: { name: "State audit project", key: "STATE" },
    },
  );
  if (!project.ok())
    throw new Error("Synthetic state project failed: " + project.status());
  await active.addInitScript(() =>
    localStorage.setItem("devcollab-theme", "dark"),
  );
  const emptySearch = await active.newPage();
  await emptySearch.goto("/projects");
  await emptySearch
    .getByLabel("Filter projects")
    .fill("No such synthetic project");
  await capture(emptySearch, "projects-empty-dark-390");
  await emptySearch.close();

  const unavailable = await active.newPage();
  await unavailable.route("**/api/v1/workspaces", (route) =>
    route.fulfill({
      status: 503,
      contentType: "application/json",
      body: JSON.stringify({ detail: "Service temporarily unavailable" }),
    }),
  );
  await unavailable.goto("/overview");
  await unavailable.getByRole("alert").waitFor();
  await capture(unavailable, "workspace-error-dark-390");
  await unavailable.close();

  const loading = await active.newPage();
  await loading.route("**/api/v1/workspaces", () => {});
  await loading.goto("/overview", { waitUntil: "domcontentloaded" });
  await loading
    .getByRole("main")
    .getByRole("status")
    .filter({ hasText: "Loading workspaces…" })
    .waitFor();
  await capture(loading, "workspace-loading-dark-390");
  await loading.close();
  const initialLoading = await active.newPage();
  await initialLoading.route("**/api/v1/auth/refresh", () => {});
  await initialLoading.goto("/overview", { waitUntil: "domcontentloaded" });
  await initialLoading
    .getByRole("heading", { name: "Opening DevCollab" })
    .waitFor();
  await capture(initialLoading, "initial-loading-dark-390");
  await initialLoading.close();
  await active.close();

  const fresh = await browser.newContext({
    baseURL,
    viewport: { width: 390, height: 900 },
  });
  const account = await fresh.request.post("/api/v1/auth/register", {
    data: {
      name: "Fresh auditor",
      email: "premium-v2-" + randomUUID() + "@example.org",
      password: randomUUID(),
    },
  });
  if (!account.ok())
    throw new Error(
      "Synthetic empty-state registration failed: " + account.status(),
    );
  const emptyWorkspace = await fresh.newPage();
  await emptyWorkspace.goto("/workspaces");
  await emptyWorkspace.getByLabel("Workspace name").waitFor();
  await capture(emptyWorkspace, "workspaces-empty-light-390");
  await fresh.close();

  await writeFile(
    output + "state-results.json",
    JSON.stringify({ results }, null, 2),
  );
  console.log(
    JSON.stringify({
      states: results.length,
      findings: results.filter((r) => r.overflow || r.violations.length),
    }),
  );
} finally {
  await browser.close();
}
