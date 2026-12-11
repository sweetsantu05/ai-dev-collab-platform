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
            body: "Deployment health checks use isolated synthetic fixtures. ".repeat(
              20,
            ),
          },
        })
      ).status(),
    ).toBe(201);
  await page.goto("/intelligence");
  await page
    .getByLabel("Question", { exact: true })
    .fill("Explain deployment health checks");
  await page
    .getByRole("button", { name: "Ask assistant", exact: true })
    .click();
  const generation = page.getByRole("region", { name: "Current generation" });
  await expect(generation).toBeVisible();
  await expect(generation.locator(".markdown")).not.toBeEmpty();
  await generation
    .getByRole("button", { name: "Cancel generation", exact: true })
    .click();
  await expect(generation).toContainText("cancelled");
  await generation
    .getByRole("button", { name: "Retry stopped generation", exact: true })
    .click();
  await expect(page.getByText("demo response", { exact: true })).toBeVisible();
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
