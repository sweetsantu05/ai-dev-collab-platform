// Baseline captures use only synthetic API data. Session cookies stay outside Git.
import { chromium } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";
import { mkdir, readFile, writeFile } from "node:fs/promises";
import { randomUUID } from "node:crypto";
const baseURL = process.env.E2E_BASE_URL ?? "http://localhost:15176";
const output = new URL(
  "../../docs/assets/liquid/premium-v2-before/",
  import.meta.url,
).pathname;
await mkdir(output, { recursive: true });
const browser = await chromium.launch({
  executablePath: process.env.CHROMIUM_PATH ?? "/usr/bin/chromium",
  headless: true,
});
const errors = [];
let meta;
const sessionFile = "/workspace/scratch/premium-v2-audit/session.json";
const metaFile = "/workspace/scratch/premium-v2-audit/fixture.json";
let context;
if (process.env.AUDIT_REUSE_FIXTURE !== "1") {
  context = await browser.newContext({
    baseURL,
    viewport: { width: 1440, height: 1000 },
  });
  const api = context.request;
  async function post(path, data, headers = {}) {
    const result = await api.post("/api/v1" + path, { headers, data });
    if (!result.ok()) throw new Error(`Fixture ${path}: ${result.status()}`);
    return result.json();
  }
  const account = await post("/auth/register", {
    name: "Morgan Ellis",
    email: `liquid-${randomUUID()}@example.org`,
    password: randomUUID(),
  });
  const headers = { Authorization: "Bearer " + account.access_token };
  const ws = await post("/workspaces", { name: "Orbit engineering" }, headers);
  const root = "/workspaces/" + ws.id;
  const project = await post(
    root + "/projects",
    {
      name: "Developer experience",
      key: "DX",
      description: "A focused workspace for the next release.",
    },
    headers,
  );
  const issues = [];
  for (const [title, status, priority] of [
    ["Stream source-grounded answers", "in_progress", "high"],
    ["Refine keyboard navigation", "todo", "medium"],
    ["Ship permission guards", "done", "high"],
    ["Document the release checklist", "backlog", "low"],
  ])
    issues.push(
      await post(
        root + "/projects/" + project.id + "/issues",
        {
          title,
          status,
          priority,
          description:
            "Synthetic visual audit fixture. Verify behavior before rollout.",
          assignee_id: account.user.id,
        },
        headers,
      ),
    );
  const ch = await post(root + "/channels", { name: "engineering" }, headers);
  await post(
    root + "/channels/" + ch.id + "/messages",
    {
      body: "Release notes are ready for review. The permission checks passed.",
      client_id: randomUUID(),
    },
    headers,
  );
  await post(
    root + "/intel/knowledge",
    {
      title: "Release playbook",
      body: '# Release playbook\n\nValidate migrations, check health endpoints, and review the rollback plan.\n\n```python\ndef ready(service):\n    return service.health == "ok"\n```',
      tags: ["release", "engineering"],
      project_id: project.id,
    },
    headers,
  );
  const capability = await api.get("/api/v1" + root + "/intel/capabilities", {
    headers,
  });
  if ((await capability.json()).provider !== "demo")
    throw new Error("Visual fixtures require demo provider");
  await post(
    root + "/intel/reviews",
    {
      code: "try:\n    work()\nexcept:\n    pass",
      language: "python",
      context: "Synthetic review fixture",
      submission_key: randomUUID(),
    },
    headers,
  );
  await post(
    root + "/github",
    { mode: "fixture", slug: "example/compass" },
    headers,
  );
  meta = { project: project.id, issue: issues[0].id };
  await writeFile(sessionFile, JSON.stringify(await context.storageState()), {
    mode: 0o600,
  });
  await writeFile(metaFile, JSON.stringify(meta), { mode: 0o600 });
} else {
  meta = JSON.parse(await readFile(metaFile, "utf8"));
  context = await browser.newContext({
    baseURL,
    viewport: { width: 1440, height: 1000 },
    storageState: sessionFile,
  });
}
const pages = [
  ["overview", "/overview"],
  ["onboarding", "/onboarding"],
  ["my-work", "/my-work"],
  ["projects", "/projects"],
  ["project-overview", `/projects/${meta.project}?tab=Overview`],
  ["board", `/projects/${meta.project}?tab=Board`],
  ["issues", `/projects/${meta.project}?tab=Issues`],
  ["backlog", `/projects/${meta.project}?tab=Backlog`],
  ["sprints", `/projects/${meta.project}?tab=Sprints`],
  ["issue-detail", `/projects/${meta.project}?issue=${meta.issue}`],
  ["assistant", "/intelligence?view=assistant"],
  ["reviews", "/intelligence"],
  ["knowledge", "/intelligence?view=knowledge"],
  ["repositories", "/repositories"],
  ["messaging", "/collaboration"],
  ["analytics", "/analytics"],
  ["audit", "/audit"],
  ["members", "/team"],
  ["account", "/account"],
  ["workspaces", "/workspaces"],
  ["not-found", "/not-a-route"],
];
const results = [];
async function capture(ctx, name, path, width = 1440, theme = "light") {
  const page = await ctx.newPage();
  page.on("pageerror", (e) => errors.push({ page: name, message: e.message }));
  await page.setViewportSize({ width, height: width < 768 ? 900 : 1000 });
  await page.addInitScript((theme) => {
    localStorage.setItem("devcollab-theme", theme);
  }, theme);
  await page.goto(path);
  await page.waitForLoadState("networkidle", { timeout: 15000 });
  if (ctx === context && new URL(page.url()).pathname === "/login")
    throw new Error("Audit session unavailable on " + path);
  await page.evaluate(() => document.fonts.ready);
  const overflow = await page.evaluate(
    () => document.documentElement.scrollWidth > innerWidth,
  );
  const brokenImages = await page.evaluate(() =>
    Array.from(document.images)
      .filter((image) => !image.complete || !image.naturalWidth)
      .map((image) => new URL(image.src).pathname),
  );
  await page.screenshot({
    path: output + name + "-" + theme + "-" + width + ".jpg",
    type: "jpeg",
    quality: 78,
    fullPage: true,
  });
  const axe = await new AxeBuilder({ page }).analyze();
  results.push({
    name,
    path,
    observedPath: new URL(page.url()).pathname,
    width,
    theme,
    overflow,
    brokenImages,
    violations: axe.violations.map((v) => ({
      id: v.id,
      impact: v.impact,
      nodes: v.nodes.map((n) => ({
        target: n.target,
        summary: n.failureSummary,
      })),
    })),
  });
  await page.close();
}
try {
  const publicContext = await browser.newContext({ baseURL });
  for (const [name, path] of [
    ...[
      ["landing", "/"],
      ["login", "/login"],
      ["registration", "/register"],
      ["forgot", "/forgot-password"],
      ["reset", "/reset-password"],
      ["verification", "/verify-email"],
    ],
  ])
    for (const theme of ["light", "dark"])
      for (const width of [390, 768, 1440])
        await capture(publicContext, name, path, width, theme);
  for (const [name, path] of pages)
    for (const theme of ["light", "dark"])
      for (const width of [390, 768, 1440])
        await capture(context, name, path, width, theme);
  await publicContext.close();
  await writeFile(sessionFile, JSON.stringify(await context.storageState()), {
    mode: 0o600,
  });
  await writeFile(
    output + "results.json",
    JSON.stringify(
      {
        baseline: "0bf099eea3d1d19109822e7adf9580ee2f7b140f",
        baseURL,
        results,
        errors,
      },
      null,
      2,
    ),
  );
  console.log(
    JSON.stringify({
      screenshots: results.length,
      overflow: results
        .filter((r) => r.overflow)
        .map((r) => r.name + "-" + r.width),
      axeCases: results.filter((r) => r.violations.length).length,
      pageErrors: errors.length,
    }),
  );
} finally {
  await browser.close();
}
