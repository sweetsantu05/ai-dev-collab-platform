import { test, expect } from "@playwright/test";
import { randomUUID } from "node:crypto";
import { syntheticMailToken } from "./mail";
import AxeBuilder from "@axe-core/playwright";

test("profile edit, password change, session revoke and recovery navigation", async ({
  page,
}) => {
  const email = "security-" + randomUUID() + "@example.org",
    password = randomUUID(),
    replacement = randomUUID();
  await page.goto("/register");
  await page.getByLabel("Name", { exact: true }).fill("Security engineer");
  await page.getByLabel("Email", { exact: true }).fill(email);
  await page.getByRole("button",{name:"Show password",exact:true}).click();
  await expect(page.getByLabel("Password",{exact:true})).toHaveAttribute("type","text");
  await page.getByRole("button",{name:"Hide password",exact:true}).click();
  await expect(page.getByLabel("Password",{exact:true})).toHaveAttribute("type","password");
  await page.getByLabel("Password", { exact: true }).fill(password);
  const workspaceList = "**/api/v1/workspaces";
  let releaseWorkspaces!: () => void;
  const pending = new Promise<void>(resolve => { releaseWorkspaces = resolve; });
  await page.route(workspaceList, async route => {
    await pending;
    await route.continue();
  }, {times: 1});
  try {
    await page.getByRole("button", { name: "Create account" }).click();
    await expect(page.getByRole("main").getByRole("status")).toHaveText("Loading workspaces…");
    await expect(page.getByRole("heading", { name: "Opening your workspace" })).toBeVisible();
    expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([]);
    await expect(page.getByRole("main").getByRole("button")).toHaveCount(0);
  } finally {
    releaseWorkspaces();
  }
  await page.getByRole("link", { name: "Profile", exact: true }).click();
  await expect(page.getByRole("heading", { name: "My profile", exact: true })).toBeVisible();
  const errorPage = await page.context().newPage();
  await errorPage.route("**/api/v1/workspaces", route => route.fulfill({
    status: 503, contentType: "application/json", body: JSON.stringify({ detail: "Service temporarily unavailable" }),
  }));
  await errorPage.goto("/overview");
  await expect(errorPage.getByRole("heading", { name: "Unable to load workspaces" })).toBeVisible();
  expect((await new AxeBuilder({ page: errorPage }).analyze()).violations).toEqual([]);
  await errorPage.unroute("**/api/v1/workspaces");
  await errorPage.getByRole("button", { name: "Retry" }).click();
  await expect(errorPage.getByRole("heading", { name: "Bring your work together" })).toBeVisible();
  await errorPage.close();
  const skip = page.getByRole("link", { name: "Skip to content" });
  await skip.focus();
  await page.keyboard.press("Enter");
  await expect(page.getByRole("main")).toBeFocused();
  expect((await new AxeBuilder({ page }).include(".account-settings").analyze()).violations).toEqual([]);
  await page.screenshot({ path: "/tmp/devcollab-account-settings-light-1440.png", fullPage: true });
  await page.setViewportSize({ width: 390, height: 844 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
  expect((await new AxeBuilder({ page }).include(".account-settings").analyze()).violations).toEqual([]);
  await page.screenshot({ path: "/tmp/devcollab-account-settings-light-mobile-390.png", fullPage: true });
  await page.setViewportSize({ width: 1280, height: 720 });
  await page.getByLabel("Name", { exact: true }).fill("Updated engineer");
  await page.getByRole("button", { name: "Save profile" }).click();
  await expect(
    page.getByRole("status").filter({ hasText: "Saved." }),
  ).toBeVisible();
  await page.getByLabel("Current password").fill(password);
  await page.getByLabel("New password", { exact: true }).fill(replacement);
  await page.getByLabel("Confirm new password").fill(replacement);
  const [passwordChange] = await Promise.all([
    page.waitForResponse(response => response.url().endsWith("/api/v1/auth/password/change") && response.request().method() === "POST"),
    page.getByRole("button", { name: "Change password" }).click(),
  ]);
  expect(passwordChange.status()).toBe(204);
  await expect(
    page.getByRole("button", { name: "Sign in", exact: true }),
  ).toBeVisible();
  await page.getByLabel("Email", { exact: true }).fill(email);
  await page.getByLabel("Password", { exact: true }).fill(replacement);
  await page.getByRole("button", { name: "Sign in", exact: true }).click();
  await page.getByRole("link", { name: "Profile", exact: true }).click();
  await expect(page.getByText("This browser", { exact: true })).toBeVisible();
  page.once("dialog", (dialog) => dialog.accept());
  await page.getByRole("button", { name: "Sign out this browser" }).click();
  await expect(
    page.getByRole("button", { name: "Sign in", exact: true }),
  ).toBeVisible();
  await page.getByRole("link", { name: "Forgot password?" }).click();
  // Both routes have an Email field. Wait for the destination before filling it;
  // otherwise a fast browser can fill the outgoing login form during navigation.
  await expect(page.getByRole("heading", { name: "Recover your account", exact: true })).toBeVisible();
  await expect(page).toHaveURL(/\/forgot-password$/);
  await page.getByLabel("Email", { exact: true }).fill(email);
  const constraints=await page.locator('form').evaluate(form=>Array.from(form.querySelectorAll('input')).map(input=>({
    name:input.name,type:input.type,valid:input.validity.valid,
    validationMessage:input.validationMessage,required:input.required,
    minLength:input.minLength,maxLength:input.maxLength,disabled:input.disabled,
  })));
  expect(constraints.every(input=>input.valid), JSON.stringify(constraints)).toBe(true);
  const [recovery] = await Promise.all([
    page.waitForResponse(response => response.url().endsWith("/api/v1/auth/password/forgot") && response.request().method() === "POST", {timeout:15000}),
    page.getByRole("button", { name: "Send recovery instructions" }).click(),
  ]);
  expect(recovery.status(), "Recovery request must be accepted before success UI").toBe(202);
  await expect(page.getByRole("status")).toContainText(
    "If this address belongs",
  );
  await page.getByRole("link", { name: "I have a recovery token" }).click();
  await page.getByLabel("One-time token").fill("invalid-synthetic-token");
  await page.getByLabel("New password", {exact:true}).fill(randomUUID());
  await page.getByRole("button", { name: "Reset password" }).click();
  await expect(page.getByRole("alert")).toContainText(
    "Invalid or expired token",
  );
  if(process.env.TEST_MAIL_CAPTURE_DIR || process.env.TEST_MAIL_CAPTURE_DOCKER==='1'){
    const reset=await syntheticMailToken(email,'reset'), finalPassword=randomUUID();
    await page.getByLabel("One-time token").fill(reset);
    await page.getByLabel("New password", {exact:true}).fill(finalPassword);
    await page.getByRole("button",{name:"Reset password",exact:true}).click();
    await expect(page.getByRole("status")).toContainText("Password updated");
    await page.getByRole("link",{name:"Return to sign in"}).click();
    await page.getByLabel("Email",{exact:true}).fill(email);
    await page.getByLabel("Password",{exact:true}).fill(finalPassword);
    await page.getByRole("button",{name:"Sign in",exact:true}).click();
    await expect(page.getByRole("link",{name:"Profile",exact:true})).toBeVisible();
    // The same private reset token cannot be used a second time.
    const replay=await page.request.post('/api/v1/auth/password/reset',{data:{token:reset,password:randomUUID()}});
    expect(replay.status()).toBe(400);
  }

});
