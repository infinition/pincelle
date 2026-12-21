import { chromium } from "playwright";
import assert from "node:assert/strict";
const browser = await chromium.launch({
  channel: "chrome",
  args: ["--enable-unsafe-swiftshader"],
});
try {
  const page = await browser.newPage({
    viewport: { width: 1360, height: 910 },
  });
  page.setDefaultTimeout(15000);
  const errors = [];
  page.on("pageerror", (e) => {
    errors.push(e);
    console.log(String(e));
  });
  page.on("console", (e) => {
    if (e.type() === "error") console.log(e.text());
  });
  await page.goto("http://127.0.0.1:8766");
  await page.waitForSelector("#start:enabled", { timeout: 6000 });
  await page.waitForTimeout(500);
  await page.screenshot({ path: "docs/screenshots/main.png" });
  await page.click("#speed");
  await page.click("#speed");
  await page.click("#start");
  await page.waitForFunction(
    () => document.querySelector("#time").value === "120",
    null,
    { timeout: 10000 },
  );
  await page.screenshot({ path: "docs/screenshots/grasp.png", fullPage: true });
  assert(await page.isVisible("#snapshot canvas"));
  assert.match(await page.locator("#snapshot p").innerText(), /détectée/);
  const finalView = await page.locator("#scene canvas").screenshot();
  await page.click("#ghost");
  assert.equal(await page.getAttribute("#ghost", "aria-pressed"), "false");
  assert(!finalView.equals(await page.locator("#scene canvas").screenshot()));
  await page.click("#ghost");
  await page.click("#start");
  assert.equal(await page.locator("tbody tr").count(), 1);
  await page.click("#reset");
  assert.match(await page.locator("#data").innerText(), /Saisie\s+Échec/);
  await page.click("[data-v=blue]");
  await page.click("#start");
  await page.waitForSelector("tbody tr:nth-child(2)");
  assert.match(await page.locator("tbody tr").first().innerText(), /Ignorée/);
  await page.click("[data-v=red]");
  await page.selectOption("#sensor", "raw");
  await page.click("#start");
  await page.waitForSelector("tbody tr:nth-child(3)");
  assert.match(await page.locator("tbody tr").first().innerText(), /Échec/);
  await page.selectOption("#sensor", "ideal");
  await page.selectOption("#cut", "manual");
  await page.click("#start");
  await page.waitForSelector("tbody tr:nth-child(4)");
  assert.match(
    await page.locator("tbody tr").first().innerText(),
    /Saisie\s+Saisie/,
  );
  const [file] = await Promise.all([
    page.waitForEvent("download"),
    page.click("#save"),
  ]);
  assert.equal(file.suggestedFilename(), "birth.csv");
  await page.click("[data-v=place]");
  await page.click("#start");
  await page.waitForFunction(
    () => document.querySelector("#time").value === "180",
    null,
    { timeout: 15000 },
  );
  assert.match(await page.locator("#data").innerText(), /Déposée\s+Échec/);
  assert.equal(await page.locator("#circuit div").count(), 7);
  await page.screenshot({ path: "docs/screenshots/place.png", fullPage: true });
  await page.locator("#time").evaluate((e) => {
    e.value = "82";
    e.dispatchEvent(new Event("input"));
  });
  await page.waitForTimeout(300);
  await page.screenshot({
    path: "docs/screenshots/transfer.png",
    fullPage: true,
  });
  await page.selectOption("#cut", "noOpen");
  await page.locator("#gp").evaluate((e) => {
    e.value = "38";
    e.dispatchEvent(new Event("input"));
  });
  assert(await page.isDisabled("#start"));
  await page.click("[data-v=life]");
  await page.click("#start");
  await page.waitForSelector("tbody tr");
  await page.click("#reset");
  const stored = await page.evaluate(() => localStorage.correction);
  assert.notEqual(stored, "[0,0]");
  await page.reload();
  await page.waitForSelector("#start:enabled");
  await page.click("[data-v=life]");
  assert.equal(await page.evaluate(() => localStorage.correction), stored);
  await page.click("#start");
  await page.waitForSelector("tbody tr");
  assert.notEqual(await page.evaluate(() => localStorage.correction), stored);
  await page.click("#reset");
  page.once("dialog", (d) => d.accept());
  await page.click("#forget");
  assert.equal(await page.evaluate(() => localStorage.correction), "[0,0]");
  await page.click("#lang");
  await page.setViewportSize({ width: 390, height: 844 });
  await page.waitForTimeout(400);
  await page.screenshot({
    path: "docs/screenshots/mobile.png",
    fullPage: true,
  });
  assert(
    await page.evaluate(() => document.documentElement.scrollWidth <= 390),
  );
  await page.click("[data-v=place]");
  assert(
    await page.evaluate(() => document.documentElement.scrollWidth <= 390),
  );
  assert.equal(errors.length, 0);
} finally {
  await browser.close();
}
