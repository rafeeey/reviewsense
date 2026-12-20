import { expect, test } from "@playwright/test";
import fixture from "../../examples/api-v1.json" with { type: "json" };

test("rejects incomplete data even if the model identity is valid", async ({ page }) => {
  const broken = { ...fixture.explain, result: { ...fixture.explain.result, scores: { NEUTRAL: 1 } } };
  await page.route("**/api/v1/**", (route) => route.fulfill({ json: broken }));
  await page.goto("/#/ulasan");
  await page.locator("textarea").fill("Biasa saja");
  await page.getByRole("button", { name: "Analisis ulasan" }).click();
  await expect(page.getByRole("alert")).toContainText("respons");
  await expect(page.getByText("0,00%", { exact: true })).toHaveCount(0);
  await page.goto("/#/batch");
  await page
    .locator("input[type=file]")
    .setInputFiles({ name: "a.csv", mimeType: "text/csv", buffer: Buffer.from("review\nbagus") });
  await page.getByRole("button", { name: "Analisis CSV" }).click();
  await expect(page.getByRole("alert")).toContainText("respons");
  await page.goto("/#/model");
  await expect(page.getByRole("alert")).toContainText("respons");
});

test("a pending request can be cancelled and times out safely", async ({ page }) => {
  await page.clock.install();
  await page.route("**/api/v1/explain", () => {});
  await page.goto("/#/ulasan");
  await page.locator("textarea").fill("Biasa saja");
  const submit = page.getByRole("button", { name: "Analisis ulasan" });
  await submit.click();
  await page.getByRole("button", { name: "Batalkan" }).click();
  await expect(page.getByRole("alert")).toContainText("dibatalkan");
  await submit.click();
  await page.clock.fastForward(61000);
  await expect(page.getByRole("alert")).toContainText("Waktu tunggu");
  await expect(submit).toBeEnabled();
});

test.beforeEach(async ({ page }) => {
  await page.route("**/health", (route) => route.fulfill({ json: { status: "ready" } }));
});

test("review result clears on edit and late results stay hidden", async ({ page }) => {
  await page.route("**/api/v1/explain", (route) => route.fulfill({ json: fixture.explain }));
  await page.goto("/#/ulasan");
  const text = page.locator("textarea");
  await text.fill("Biasa saja");
  const analyze = page.getByRole("button", { name: "Analisis ulasan" });
  await analyze.click();
  await expect(page.getByText("85,44%").first()).toBeVisible();
  await expect(page.getByText(/disembunyikan/)).toBeVisible();
  await text.fill("berubah");
  await expect(page.getByText("85,44%")).toHaveCount(0);
  await page.route("**/api/v1/explain", async (route) => {
    await new Promise((resolve) => setTimeout(resolve, 300));
    await route.fulfill({ json: fixture.explain });
  });
  await analyze.click();
  await text.fill("ulasan baru");
  await page.waitForTimeout(400);
  await expect(page.getByText("85,44%")).toHaveCount(0);
});

test("safe validation and retry", async ({ page }) => {
  await page.route("**/api/v1/explain", (route) =>
    route.fulfill({ status: 422, json: fixture.invalid }),
  );
  await page.goto("/#/ulasan");
  await page.locator("textarea").fill("123");
  await page.getByRole("button", { name: "Analisis ulasan" }).click();
  await expect(page.getByRole("alert")).toContainText("huruf");
  await page.route("**/api/v1/explain", (route) => route.fulfill({ status: 503, json: {} }));
  await page.locator("textarea").fill("baik");
  await page.getByRole("button", { name: "Analisis ulasan" }).click();
  await expect(page.getByRole("alert")).toContainText(/tersedia/);
});

test("wrong download type never saves, mismatch invalidates active batch", async ({ page }) => {
  await page.route("**/api/v1/analyze/batch", (route) => route.fulfill({ json: fixture.batch }));
  await page.goto("/#/batch");
  await page.locator("input[type=file]").setInputFiles({
    name: "a.csv",
    mimeType: "text/csv",
    buffer: Buffer.from("review\nbagus\nqzxvplmnbtr"),
  });
  await page.getByRole("button", { name: "Analisis CSV" }).click();
  await expect(page.getByText("qzxvplmnbtr").first()).toBeVisible();
  await page.getByRole("link", { name: "Laporan", exact: true }).first().click();
  const save = page.getByRole("button", { name: "Unduh Excel" });
  await page.route("**/api/v1/reports/excel", (route) => route.fulfill({ json: {} }));
  await save.click();
  await expect(page.getByRole("alert")).toContainText(/unduhan/);
  await page.route("**/api/v1/reports/excel", (route) => route.fulfill({ status: 409, json: {} }));
  await save.click();
  await expect(page.getByRole("alert")).toContainText(/berubah/);
  await expect(save).toHaveCount(0);
});
