// UI review screenshots: node tools/shoot_ui.js <outdir> [base] [ids...]
const path = require("path");
const { chromium } = require("playwright-core");
const out = process.argv[2];
const base = process.argv[3] || "http://127.0.0.1:8765/";
const ids = process.argv.slice(4).length ? process.argv.slice(4) : ["h07", "s05"];
(async () => {
  const browser = await chromium.launch({ executablePath: process.env.CHROME_PATH || "E:/tools/ms-playwright/chromium-1234/chrome-win64/chrome.exe" });
  for (const id of ids) for (const [w, h] of [[1440, 900], [390, 844], [1920, 945], [1366, 768]]) {
    const page = await browser.newPage({ viewport: { width: w, height: h } });
    const errors = [];
    page.on("pageerror", (e) => errors.push(e.message));
    page.on("console", (m) => m.type() === "error" && errors.push(m.text()));
    await page.goto(base + "#" + id);
    await page.waitForSelector("tr.row", { timeout: 60000 });
    await page.waitForTimeout(400);
    console.log("shot", id, w); await page.screenshot({ path: path.join(out, `${id}_${w}.png`), fullPage: w === 390, timeout: 90000 });
    const sw = await page.evaluate(() => document.documentElement.scrollWidth);
    console.log(id, w, "scrollWidth", sw, errors.length ? "ERRORS " + errors.join(" | ") : "ok");
    await page.close();
  }
  await browser.close();
})();
