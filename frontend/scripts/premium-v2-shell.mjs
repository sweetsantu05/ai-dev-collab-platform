// Inspect the tablet rail with a synthetic workspace and real API data.
import { chromium } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";
import { mkdir, writeFile } from "node:fs/promises";
import { randomUUID } from "node:crypto";

const baseURL = process.env.E2E_BASE_URL ?? "http://localhost:15176";
const output = new URL("../../docs/assets/liquid/premium-v2-after/", import.meta.url).pathname;
await mkdir(output, { recursive: true });
const browser = await chromium.launch({
  executablePath: process.env.CHROMIUM_PATH ?? "/usr/bin/chromium",
});
const results = [];
try {
  const context = await browser.newContext({ baseURL, viewport: { width: 768, height: 900 } });
  const owner = await context.request.post("/api/v1/auth/register", {
    data: {
      name: "Tablet auditor",
      email: "tablet-" + randomUUID() + "@example.org",
      password: randomUUID(),
    },
  });
  if (!owner.ok()) throw new Error("Synthetic registration failed: " + owner.status());
  const headers = { Authorization: "Bearer " + (await owner.json()).access_token };
  const workspace = await context.request.post("/api/v1/workspaces", {
    headers,
    data: { name: "Tablet audit workspace" },
  });
  if (!workspace.ok()) throw new Error("Synthetic workspace failed: " + workspace.status());
  const project = await context.request.post("/api/v1/workspaces/" + (await workspace.json()).id + "/projects", {
    headers,
    data: { name: "Tablet audit project", key: "TABLET" },
  });
  if (!project.ok()) throw new Error("Synthetic project failed: " + project.status());
  for (const width of [768, 1024]) {
    for (const theme of ["light", "dark"]) {
      const page = await context.newPage();
      await page.setViewportSize({ width, height: 900 });
      await page.addInitScript((value) => localStorage.setItem("devcollab-theme", value), theme);
      await page.goto("/projects");
      await page.getByRole("heading", { name: "Projects", exact: true }).waitFor();
      await page.getByText("Tablet audit project").first().waitFor();
      await page.evaluate(() => document.fonts.ready);
      const metrics = await page.evaluate(() => {
        const rail = document.querySelector(".sidebar").getBoundingClientRect();
        const main = document.querySelector("main").getBoundingClientRect();
        return {
          overflow: document.documentElement.scrollWidth > innerWidth,
          railWidth: Math.round(rail.width),
          mainWidth: Math.round(main.width),
          labelsClipped: [...document.querySelectorAll(".side-navigation a")].some(
            (link) => link.scrollWidth > link.clientWidth + 1,
          ),
        };
      });
      const axe = await new AxeBuilder({ page }).analyze();
      const name = `projects-${theme}-${width}-tablet-rail`;
      await page.screenshot({ path: output + name + ".jpg", type: "jpeg", quality: 78, fullPage: true });
      results.push({ name, ...metrics, violations: axe.violations.map((v) => v.id) });
      await page.close();
    }
  }
  await writeFile(output + "tablet-rail-results.json", JSON.stringify({ results }, null, 2));
  console.log(JSON.stringify({ results }));
  if (results.some((r) => r.overflow || r.labelsClipped || r.violations.length)) process.exitCode = 1;
  await context.close();
} finally {
  await browser.close();
}
