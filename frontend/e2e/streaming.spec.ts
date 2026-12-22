import { test, expect } from "@playwright/test";
import { randomUUID } from "node:crypto";
test("assistant streams demo output, cancels and retries one durable request", async ({
  page,
}) => {
  const registered = await page.request.post("/api/v1/auth/register", {
    data: {
      name: "Streaming engineer",
      email: "stream-browser-" + randomUUID() + "@example.org",
      password: randomUUID(),
    },
  });
  expect(registered.status()).toBe(201);
  const account = await registered.json(),
    headers = { Authorization: "Bearer " + account.access_token };
  const workspace = await (
    await page.request.post("/api/v1/workspaces", {
      headers,
      data: { name: "Streaming lab" },
    })
  ).json();
  const root = "/api/v1/workspaces/" + workspace.id;
  for (let i = 0; i < 5; i++)
    expect(
      (
        await page.request.post(root + "/intel/knowledge", {
          headers,
          data: {
            title: "Deployment " + i,
            body: `Deployment guide ${i}: health checks use isolated synthetic fixtures. `.repeat(
              20,
            ),
          },
        })
      ).status(),
    ).toBe(201);
  await page.goto("/intelligence");
  const composer = page.getByLabel("Question", { exact: true });
  await composer.fill("Explain deployment health checks");
  await composer.press("Shift+Enter");
  await expect(composer).toHaveValue("Explain deployment health checks\n");
  await composer.press("Enter");
  const generation = page.getByRole("region", { name: "Current generation" });
  await expect(generation).toBeVisible();
  await expect(generation.locator(".markdown")).not.toBeEmpty();
  await generation
    .getByRole("button", { name: "Cancel generation", exact: true })
    .click();
  await expect(generation).toContainText("cancelled");
  // Recover the persisted request even when the browser has lost its saved ID.
  await page.evaluate(() => sessionStorage.clear());
  await page.reload();
  await page.getByText("Saved generations", { exact: true }).click();
  await page.getByRole("button", { name: /^Recover generation/ }).click();
  await expect(generation).toContainText("cancelled");
  await expect(generation.locator(".markdown")).not.toBeEmpty();

  const [retriedStream] = await Promise.all([
    page.waitForResponse(response =>
      response.url().endsWith("/stream") && response.request().method() === "POST"
    ),
    generation.getByRole("button", { name: "Retry stopped generation", exact: true }).click(),
  ]);
  expect(retriedStream.status()).toBe(200);
  // The app renders the conversation after the terminal frame. The
  // browser's response can remain open after that frame has been consumed.
  await page.getByText("demo response", { exact: true }).waitFor({ state: "visible" });
  const threads = await (
    await page.request.get(root + "/intel/conversations", { headers })
  ).json();
  expect(threads).toHaveLength(1);
  const thread = await (
    await page.request.get(root + "/intel/conversations/" + threads[0].id, {
      headers,
    })
  ).json();
  expect(thread.messages).toHaveLength(1);
  await page.reload();
  await expect(page.getByText("demo response", { exact: true })).toBeVisible();
});

test("lost completion response reuses the request key without a second generation", async ({
  page,
}) => {
  const account = await (
    await page.request.post("/api/v1/auth/register", {
      data: {
        name: "Recovery engineer",
        email: "lost-stream-" + randomUUID() + "@example.org",
        password: randomUUID(),
      },
    })
  ).json();
  const headers = { Authorization: "Bearer " + account.access_token };
  const workspace = await (
    await page.request.post("/api/v1/workspaces", {
      headers,
      data: { name: "Lost completion lab" },
    })
  ).json();
  const root = "/api/v1/workspaces/" + workspace.id;
  let streams = 0;
  await page.route("**/assistant/requests/*/stream", async (route) => {
    streams++;
    const response = await route.fetch();
    expect(response.status()).toBe(200);
    // The real backend commits before the browser loses its response.
    await route.abort("failed");
  });
  await page.goto("/intelligence");
  await page.getByLabel("Question", { exact: true }).fill("Explain recovery");
  await page
    .getByRole("button", { name: "Ask assistant", exact: true })
    .click();
  await expect(page.getByRole("alert")).toBeVisible();
  await page.unroute("**/assistant/requests/*/stream");
  await page
    .getByRole("button", { name: "Ask assistant", exact: true })
    .click();
  await expect(page.getByText("demo response", { exact: true })).toBeVisible();
  expect(streams).toBe(1);
  const threads = await (
    await page.request.get(root + "/intel/conversations", { headers })
  ).json();
  expect(threads).toHaveLength(1);
  const thread = await (
    await page.request.get(root + "/intel/conversations/" + threads[0].id, {
      headers,
    })
  ).json();
  expect(thread.messages).toHaveLength(1);
});

test("request-data erasure stops generation and clears retained partial output", async ({
  page,
}) => {
  const response = await page.request.post("/api/v1/auth/register", {
    data: {
      name: "Erasure engineer",
      email: "erase-stream-" + randomUUID() + "@example.org",
      password: randomUUID(),
    },
  });
  expect(response.status()).toBe(201);
  const account = await response.json(),
    headers = { Authorization: "Bearer " + account.access_token };
  const workspace = await (
    await page.request.post("/api/v1/workspaces", {
      headers,
      data: { name: "Erasure lab" },
    })
  ).json();
  const root = "/api/v1/workspaces/" + workspace.id;
  for (let i = 0; i < 5; i++)
    await page.request.post(root + "/intel/knowledge", {
      headers,
      data: {
        title: "Retention " + i,
        body: `Retention guide ${i}: privacy cleanup uses private synthetic fixtures. `.repeat(
          20,
        ),
      },
    });
  await page.goto("/intelligence");
  await page
    .getByLabel("Question", { exact: true })
    .fill("Explain retention privacy cleanup");
  const [created] = await Promise.all([
    page.waitForResponse(
      (r) =>
        r.url().endsWith("/assistant/requests") &&
        r.request().method() === "POST",
    ),
    page.getByRole("button", { name: "Ask assistant", exact: true }).click(),
  ]);
  const row = await created.json();
  const current = page.getByRole("region", { name: "Current generation" });
  await expect(current.locator(".markdown")).not.toBeEmpty();
  page.once("dialog", (dialog) => dialog.accept());
  await current
    .getByRole("button", { name: "Delete request data", exact: true })
    .click();
  await expect(
    page.getByText(
      "Request data removed. Completed answers remain in conversation history.",
      { exact: true },
    ),
  ).toBeVisible();
  const stored = await (
    await page.request.get(root + "/assistant/requests/" + row.id, { headers })
  ).json();
  expect(stored.content_removed).toBe(true);
  expect(stored.partial).toBe("");
  expect(
    (
      await page.request.post(
        root + "/assistant/requests/" + row.id + "/retry",
        { headers, data: { attempt: stored.attempt } },
      )
    ).status(),
  ).toBe(410);
});
