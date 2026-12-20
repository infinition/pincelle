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
  await page.screenshot({ path: "docs/screenshots/grasp.png" });
  assert.match(await page.locator("#data").innerText(), /Saisie\s+Échec/);
  await page.click("[data-v=blue]");
  await page.click("#start");
  await page.waitForSelector("tbody tr:nth-child(2)");
  await page.click("[data-v=life]");
  await page.click("#start");
  await page.waitForSelector("tbody tr");
  await page.click("#reset");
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
  assert.equal(errors.length, 0);
} finally {
  await browser.close();
}
