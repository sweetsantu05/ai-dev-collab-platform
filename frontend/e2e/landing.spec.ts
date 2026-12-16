import { test, expect } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";
test("public product previews, theme controls and signup navigation work without invented product data", async ({
  page,
}) => {
  // A public page must not wait on an unknown session. Hold the real refresh
  // request, prove public content renders, then release it to the actual backend.
  let release = () => {};
  const gate = new Promise<void>((resolve) => {
    release = resolve;
  });
  await page.route("**/api/v1/auth/refresh", async (route) => {
    await gate;
    await route.continue();
  });
  const refreshed = page.waitForResponse((response) =>
    response.url().endsWith("/api/v1/auth/refresh"),
  );
  await page.goto("/", { waitUntil: "domcontentloaded" });
  try {
    await expect(page.getByRole("heading", { level: 1 })).toContainText(
      "shared context",
    );
  } finally {
    release();
  }
  await refreshed;
  await page.unroute("**/api/v1/auth/refresh");
  expect((await page.request.get("/appearance-init.js")).status()).toBe(200);
  expect((await page.request.get("/liquid-mark.svg")).status()).toBe(200);
  await expect(page.getByRole("heading", { level: 1 })).toContainText(
    "shared context",
  );
  await expect(
    page.getByText("Actual interface. Synthetic example data.", {
      exact: true,
    }),
  ).toBeVisible();
  await page
    .getByRole("button", { name: "Project board", exact: true })
    .click();
  await expect(
    page.getByRole("img", {
      name: "An ordered project board with synthetic engineering issues",
      exact: true,
    }),
  ).toBeVisible();
  await expect
    .poll(() =>
      page
        .getByRole("img", {
          name: "An ordered project board with synthetic engineering issues",
          exact: true,
        })
        .evaluate((image: HTMLImageElement) => image.naturalWidth),
    )
    .toBeGreaterThan(0);
  const preview = page.getByRole("button", {
    name: "View screenshot: Project board",
    exact: true,
  });
  await preview.click();
  await expect(
    page.getByRole("dialog", { name: "Product screenshot", exact: true }),
  ).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(preview).toBeFocused();
  const widths = [320, 360, 375, 390, 430, 768, 1024, 1280, 1440, 1920];
  for (const width of widths) {
    await page.setViewportSize({ width, height: 900 });
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(width);
  }
  await page.setViewportSize({ width: 1440, height: 900 });
  await page
    .getByRole("button", { name: "Appearance settings", exact: true })
    .click();
  await page.getByRole("button", { name: "Dark", exact: true }).click();
  await page.keyboard.press("Escape");
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
  expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([]);
  for (const width of widths) {
    await page.setViewportSize({ width, height: 900 });
    expect(
      await page.evaluate(() => document.documentElement.scrollWidth),
    ).toBeLessThanOrEqual(width);
  }
  await page
    .getByRole("link", { name: "Create your workspace", exact: true })
    .click();
  await expect(page).toHaveURL(/\/register$/);
  await expect(
    page.getByRole("button", { name: "Create account", exact: true }),
  ).toBeVisible();
});
