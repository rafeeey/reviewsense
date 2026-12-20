import { readFile } from "node:fs/promises";
import { expect, test } from "@playwright/test";

test("a failed upload can be replaced by an unknown-only batch without leaking text", async ({
  page,
}) => {
  const marker = "qzxvplmnbtr";
  const logs: string[] = [];
  page.on("console", (msg) => logs.push(msg.text()));
  await page.goto("/#/batch");
  const upload = page.locator('input[type="file"]');
  const analyze = page.getByRole("button", { name: "Analisis CSV", exact: true });
  await upload.setInputFiles({
    name: "a.csv",
    mimeType: "text/csv",
    buffer: Buffer.from(`review\n${marker}\n123`),
  });
  await analyze.click();
  await expect(page.getByRole("alert")).toContainText("Baris 2");
  await upload.setInputFiles({
    name: "a.csv",
    mimeType: "text/csv",
    buffer: Buffer.from(`review\n${marker}`),
  });
  await analyze.click();
  await page.getByRole("link", { name: "Lihat wawasan" }).click();
  await expect(page.getByText(/satu pun/)).toBeVisible();
  await expect(page.getByText("100,00%")).toBeVisible();
  await expect(page.getByText(marker)).toHaveCount(0);
  expect(page.url()).not.toContain(marker);
  expect(logs.join("")).not.toContain(marker);
  expect(
    await page.evaluate(() => JSON.stringify([localStorage, sessionStorage, history.state])),
  ).not.toContain(marker);
  await page.reload();
  await expect(page.getByText("Belum ada analisis CSV")).toBeVisible();
});

const labels = {
  NEGATIVE: "Negatif",
  NEUTRAL: "Netral",
  POSITIVE: "Positif",
  UNKNOWN: "Tidak dikenali",
};
const percent = new Intl.NumberFormat("id-ID", {
  style: "percent",
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
});

test("review analysis requires submission and shows the live label and scores", async ({ page }) => {
  const submissions: string[] = [];
  page.on("request", (request) => {
    if (request.method() === "POST" && /\/api\/v1\/(predict|explain)$/.test(request.url())) {
      submissions.push(request.postDataJSON().review);
    }
  });
  await page.goto("/#/ulasan");
  const input = page.locator("textarea");
  const analyze = page.getByRole("button", { name: "Analisis ulasan", exact: true });
  await input.fill("Biasa saja");
  await expect(analyze).toBeEnabled();
  expect(submissions).toEqual([]);
  const response = page.waitForResponse(
    (response) => response.request().method() === "POST" && response.url().endsWith("/api/v1/explain"),
  );
  await analyze.press("Enter");
  const explained = await response;
  expect(explained.ok()).toBe(true);
  const { result } = await explained.json();
  expect(result.prediction).toBe("NEUTRAL");
  await expect(page.getByText("Netral", { exact: true }).first()).toBeVisible();
  for (const score of Object.values(result.scores) as number[]) {
    await expect(page.getByText(percent.format(score), { exact: true }).first()).toBeVisible();
  }
  await expect(page.getByText(/tidak dikalibrasi|belum dikalibrasi/i).first()).toBeVisible();
  expect(submissions).toEqual(["Biasa saja"]);

  await input.fill("qzxvplmnbtr");
  await expect(page.getByText(percent.format(result.model_score), { exact: true })).toHaveCount(0);
  await analyze.click();
  await expect(page.getByText(labels.UNKNOWN, { exact: true }).first()).toBeVisible();
  await expect(page.getByText(percent.format(result.model_score), { exact: true })).toHaveCount(0);
  expect(submissions).toEqual(["Biasa saja", "qzxvplmnbtr"]);

  await input.fill("baik jelek");
  await analyze.click();
  await expect(page.getByText(labels.NEGATIVE, { exact: true }).first()).toBeVisible();
  await expect(page.getByText(/Skor rendah/i).first()).toBeVisible();

  await input.fill("Aplikasi sangat membantu");
  await analyze.click();
  await expect(page.getByRole("cell", { name: "membantu", exact: true })).toBeVisible();
  await expect(page.getByText("Skor keputusan", { exact: false }).last()).toBeVisible();

  await input.fill("123");
  await analyze.click();
  await expect(page.getByRole("alert")).toContainText(/huruf/i);
  await expect(page.getByText(labels.UNKNOWN, { exact: true })).toHaveCount(0);
});

test("batch analysis preserves rows across pages and exports the active file", async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 800 });
  await page.goto("/#/batch");
  const upload = page.locator("input[type=file]");
  const analyze = page.getByRole("button", { name: "Analisis CSV", exact: true });
  const saveCsv = page.getByRole("button", { name: "Unduh CSV", exact: true });
  const literal = "<mark>bagus</mark>";
  const original = [
    literal,
    "qzxvplmnbtr",
    "=SUM(1) bagus",
    ...Array.from({ length: 7 }, (_, i) => `aplikasi sangat membantu ${i + 4}`),
    "Biasa saja baris terakhir",
  ];
  await upload.setInputFiles({
    name: "ulasan.csv",
    mimeType: "text/csv",
    buffer: Buffer.from(`review\n${original.join("\n")}\n`),
  });
  await expect(saveCsv).toBeHidden();
  const response = page.waitForResponse(
    (response) =>
      response.request().method() === "POST" && response.url().endsWith("/api/v1/analyze/batch"),
  );
  await analyze.click();
  const analyzed = await response;
  expect(analyzed.ok()).toBe(true);
  const { rows, summary, model_sha256: modelSha } = await analyzed.json();
  expect(rows.map((row: { review: string }) => row.review)).toEqual(original);
  const table = page.getByRole("table").filter({ hasText: literal });
  await expect(table.getByRole("row")).toHaveCount(11);
  for (const [i, review] of original.slice(0, 10).entries()) {
    const row = table.getByRole("row").nth(i + 1);
    await expect(row.getByText(review, { exact: true })).toBeVisible();
    await expect(
      row.getByText(labels[rows[i].result.prediction as keyof typeof labels], { exact: true }),
    ).toBeVisible();
  }
  await page.getByRole("button", { name: "Berikutnya", exact: true }).click();
  await expect(page.getByRole("row").filter({ hasText: original[10] })).toHaveCount(1);
  await expect(page.getByRole("row").filter({ hasText: literal })).toHaveCount(0);

  const csvResponse = page.waitForResponse(
    (response) =>
      response.url().endsWith("/api/v1/analyze/batch") &&
      response.request().headers().accept === "text/csv",
  );
  const csvDownload = page.waitForEvent("download");
  await saveCsv.click();
  const csv = await csvDownload;
  expect(csv.suggestedFilename()).toMatch(/\.csv$/);
  expect((await csvResponse).request().headers()["x-expected-model-sha256"]).toBe(modelSha);
  const csvText = await readFile(await csv.path(), "utf8");
  expect(csvText).toContain("'=SUM(1) bagus");
  expect(csvText).toContain(literal);
  expect(csvText.indexOf(literal)).toBeLessThan(csvText.indexOf(original[10]));

  await page.getByRole("link", { name: "Wawasan", exact: true }).first().click();
  await expect(page.getByText("Distribusi sentimen", { exact: true }).first()).toBeVisible();
  const phrase = page.getByRole("row").filter({ has: page.getByText("membantu", { exact: true }) });
  await expect(phrase.getByRole("cell", { name: /^7 \/ / })).toBeVisible();
  const distribution = page.getByRole("table").filter({ hasText: labels.UNKNOWN });
  for (const entry of summary.distribution) {
    const label = labels[entry.label as keyof typeof labels];
    const row = distribution.getByRole("row").filter({ has: page.getByText(label, { exact: true }) });
    await expect(row.getByText(String(entry.count), { exact: true })).toBeVisible();
    await expect(row.getByText(percent.format(entry.percentage / 100), { exact: true })).toBeVisible();
  }

  await page.getByRole("link", { name: "Laporan", exact: true }).first().click();
  const excelResponse = page.waitForResponse("**/api/v1/reports/excel");
  const excelDownload = page.waitForEvent("download");
  await page.getByRole("button", { name: "Unduh Excel", exact: true }).click();
  const excel = await excelDownload;
  expect(excel.suggestedFilename()).toMatch(/\.xlsx$/);
  expect((await excelResponse).request().headers()["x-expected-model-sha256"]).toBe(modelSha);
  expect((await readFile(await excel.path())).subarray(0, 4)).toEqual(Buffer.from([80, 75, 3, 4]));

  await page.getByRole("link", { name: "Analisis CSV", exact: true }).first().click();
  await upload.setInputFiles({
    name: "invalid.csv",
    mimeType: "text/csv",
    buffer: Buffer.from("review\nbagus\n123\n"),
  });
  await expect(saveCsv).toBeHidden();
  await expect(page.getByRole("row").filter({ hasText: original[10] })).toHaveCount(0);
  await analyze.click();
  await expect(page.getByRole("alert")).toContainText(/2/);
  await expect(saveCsv).toBeHidden();
  await page.getByRole("link", { name: "Laporan", exact: true }).first().click();
  await expect(page.getByRole("button", { name: "Unduh Excel", exact: true })).toBeHidden();
});

test("navigation, themes and metrics work at a 320px viewport", async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 800 });
  await page.goto("/");
  const noPageOverflow = () =>
    expect
      .poll(() => page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth))
      .toBeLessThanOrEqual(0);
  await noPageOverflow();
  const menu = page.getByRole("button", { name: /menu/i });
  if (await menu.isVisible()) await menu.press("Enter");
  await page
    .getByRole("link", { name: /Kinerja model/ })
    .first()
    .press("Enter");
  await expect(page).toHaveURL(/#\/model$/);
  await expect(page.getByText("Macro-F1", { exact: true }).first()).toBeVisible();
  const matrix = page.getByRole("region", { name: "Matriks kebingungan" });
  await matrix.focus();
  await matrix.press("ArrowRight");
  await expect.poll(() => matrix.evaluate((node) => node.scrollLeft)).toBeGreaterThan(0);
  await noPageOverflow();

  const light = await page.locator("body").evaluate((body) => getComputedStyle(body).backgroundColor);
  const darkMode = page.getByRole("button", { name: "Mode gelap", exact: true });
  if (!(await darkMode.isVisible()) && (await menu.isVisible())) await menu.press("Enter");
  await darkMode.press("Enter");
  await expect(page.getByRole("button", { name: "Mode terang", exact: true })).toBeVisible();
  await expect
    .poll(() => page.locator("body").evaluate((body) => getComputedStyle(body).backgroundColor))
    .not.toBe(light);
  await noPageOverflow();
});
