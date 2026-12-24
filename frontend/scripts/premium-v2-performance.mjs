// Local unthrottled development-server timing sample; not field Core Web Vitals.
import { chromium } from "@playwright/test";
import { writeFile } from "node:fs/promises";
import { randomUUID } from "node:crypto";

const baseURL = process.env.E2E_BASE_URL ?? "http://localhost:15176";
const browser = await chromium.launch({
  executablePath: process.env.CHROMIUM_PATH ?? "/usr/bin/chromium",
});
const results = [];
try {
  const fixture = await browser.newContext({ baseURL });
  const email = "timing-" + randomUUID() + "@example.org";
  const password = randomUUID();
  const account = await fixture.request.post("/api/v1/auth/register", {
    data: { name: "Timing auditor", email, password },
  });
  if (!account.ok())
    throw new Error("Timing fixture registration failed: " + account.status());
  const token = (await account.json()).access_token;
  const workspace = await fixture.request.post("/api/v1/workspaces", {
    headers: { Authorization: "Bearer " + token },
    data: { name: "Timing workspace" },
  });
  if (!workspace.ok())
    throw new Error("Timing fixture workspace failed: " + workspace.status());
  await fixture.close();
  for (const [name, path] of [
    ["landing", "/"],
    ["overview", "/overview"],
  ]) {
    for (const width of [390, 1440]) {
      for (let trial = 1; trial <= 3; trial++) {
        const context = await browser.newContext({
          baseURL,
          viewport: { width, height: 900 },
        });
        if (name === "overview") {
          const login = await context.request.post("/api/v1/auth/login", {
            data: { email, password },
          });
          if (!login.ok())
            throw new Error("Timing fixture login failed: " + login.status());
        }
        const page = await context.newPage();
        await page.addInitScript(() => {
          window.__auditTiming = { lcp: 0, cls: 0 };
          new PerformanceObserver((list) => {
            const entry = list.getEntries().at(-1);
            if (entry) window.__auditTiming.lcp = entry.startTime;
          }).observe({ type: "largest-contentful-paint", buffered: true });
          new PerformanceObserver((list) => {
            for (const entry of list.getEntries())
              if (!entry.hadRecentInput)
                window.__auditTiming.cls += entry.value;
          }).observe({ type: "layout-shift", buffered: true });
        });
        await page.goto(path, { waitUntil: "domcontentloaded" });
        await page.waitForLoadState("networkidle");
        await page.evaluate(() => document.fonts.ready);
        await page.waitForTimeout(200);
        const timing = await page.evaluate(() => ({
          fcp:
            performance.getEntriesByName("first-contentful-paint")[0]
              ?.startTime ?? null,
          ...window.__auditTiming,
          observedPath: location.pathname,
        }));
        if (timing.observedPath !== path)
          throw new Error("Timing route mismatch: " + timing.observedPath);
        results.push({ name, width, trial, ...timing });
        await context.close();
      }
    }
  }
  const output = new URL(
    "../../docs/assets/liquid/premium-v2-before/performance.json",
    import.meta.url,
  ).pathname;
  await writeFile(
    output,
    JSON.stringify(
      {
        baseURL,
        browser: browser.version(),
        sample: "Local Vite development server, no throttling",
        results,
      },
      null,
      2,
    ),
  );
  console.log(JSON.stringify(results));
} finally {
  await browser.close();
}
