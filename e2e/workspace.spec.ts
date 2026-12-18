import { test, expect, type Page } from "@playwright/test";
import { readFileSync } from "node:fs";

async function login(page: Page, user: "avery" | "jordan") {
  await page.goto("/");
  await page.getByLabel("Username").fill(user);
  await page
    .getByLabel("Password")
    .fill(readFileSync("/run/secrets/" + user, "utf8"));
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(
    page.getByRole("heading", {
      name: "Welcome, " + (user === "avery" ? "Avery" : "Jordan"),
    }),
  ).toBeVisible();
  await expect(
    page.getByRole("heading", { name: "Measurement history" }),
  ).toBeVisible();
}

test("signed out, login, API-backed trends, source details and revocation", async ({
  page,
}) => {
  await page.goto("/measurements/00000000-0000-0000-0000-000000000000");
  await expect(page.getByLabel("Username")).toBeVisible();
  await page.screenshot({ path: "/artifacts/login.png" });
  await login(page, "avery");
  const records = await page.request.get("/api/v1/measurements?limit=50");
  expect(records.status()).toBe(200);
  const { items } = await records.json();
  expect(items.length).toBe(30);
  expect(await page.locator(".card").count()).toBe(3);
  await page.screenshot({ path: "/artifacts/overview.png", fullPage: true });
  await page
    .getByRole("button", { name: /Hemoglobin/ })
    .first()
    .click();
  await expect(
    page.getByRole("heading", { name: "Hemoglobin trend" }),
  ).toBeVisible();
  await page
    .getByLabel("Filter measurements")
    .selectOption({ label: "Hemoglobin" });
  const sample = items.find((r: { code: string }) => r.code === "718-7");
  await page.locator(".reading").first().click();
  const detail = page.getByRole("dialog");
  await expect(detail).toContainText(sample.source_record_id);
  await expect(detail).toContainText(sample.provenance.method);
  await expect(detail).toContainText(
    String(Number(sample.value)) + " " + sample.unit,
  );
  await page.screenshot({ path: "/artifacts/provenance.png" });
  await page.keyboard.press("Escape");
  await page.getByRole("button", { name: "Sign out" }).click();
  await expect(page.getByLabel("Username")).toBeVisible();
  expect((await page.request.get("/api/v1/me")).status()).toBe(401);
  await page.goto("/measurements/" + sample.id);
  await expect(page.getByLabel("Username")).toBeVisible();
  await expect(page.getByText(sample.source_record_id)).toHaveCount(0);
});

test("separate browser sessions cannot open one another's records", async ({
  page,
  browser,
}) => {
  await login(page, "avery");
  const other = await browser.newPage({
    baseURL: "http://web:5173",
    viewport: { width: 390, height: 844 },
  });
  await login(other, "jordan");
  for (const side of [page, other]) {
    const own = (await (await side.request.get("/api/v1/measurements")).json())
      .items[0];
    const foreign = side === page ? other : page;
    expect(
      (await foreign.request.get("/api/v1/measurements/" + own.id)).status(),
    ).toBe(404);
    await foreign.goto("/measurements/" + own.id);
    await expect(foreign.getByRole("dialog")).toContainText(
      "This measurement is unavailable",
    );
    await expect(foreign.getByText(own.source_record_id)).toHaveCount(0);
    await foreign.getByRole("button", { name: "Close details" }).click();
  }
  await expect(
    other.getByRole("heading", { name: "Welcome, Jordan" }),
  ).toBeVisible();
  expect(
    await other.evaluate(
      () => document.documentElement.scrollWidth <= window.innerWidth,
    ),
  ).toBeTruthy();
  await other.screenshot({ path: "/artifacts/mobile.png", fullPage: true });
  await other.close();
});
