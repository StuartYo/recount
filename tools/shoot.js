// Screenshots of the demo with a local headless Chromium (no install outside this folder).
// node tools/shoot.js <outdir> [url]
const path = require("path");
process.env.PLAYWRIGHT_BROWSERS_PATH = process.env.PLAYWRIGHT_BROWSERS_PATH || "E:/tools/ms-playwright";
const { chromium } = require("playwright-core");

const out = process.argv[2] || "shots";
const base = process.argv[3] || "http://127.0.0.1:8765/";
const views = [["1440", 1440, 900], ["1920", 1920, 945], ["1366", 1366, 768], ["390", 390, 844]];

(async () => {
  const browser = await chromium.launch({ executablePath: process.env.CHROME_PATH || "E:/tools/ms-playwright/chromium-1234/chrome-win64/chrome.exe" });
  for (const [name, w, h] of views) {
    const page = await browser.newPage({ viewport: { width: w, height: h }, deviceScaleFactor: 1 });
    const errors = [];
    page.on("pageerror", (e) => errors.push(e.message));
    page.on("console", (m) => m.type() === "error" && errors.push(m.text()));
    await page.goto(base + "#h07");
    await page.waitForSelector("tr.row");
    await page.waitForTimeout(300);
    await page.screenshot({ path: path.join(out, `h07_${name}.png`), fullPage: true });
    if (name === "1440" || name === "390") {
      await page.click("tr.row");
      await page.waitForTimeout(200);
      await page.screenshot({ path: path.join(out, `h07_detail_${name}.png`), fullPage: true });
      await page.goto(base + "#h08");
      await page.waitForFunction(() => document.querySelector("#title").textContent.includes("Break"));
      await page.waitForTimeout(300);
      await page.screenshot({ path: path.join(out, `h08_clean_${name}.png`), fullPage: true });
      await page.goto(base + "#h04");
      await page.waitForFunction(() => document.querySelector("#title").textContent.includes("Peer"));
      await page.click("#t-all");
      await page.waitForTimeout(300);
      await page.screenshot({ path: path.join(out, `h04_all_${name}.png`), fullPage: true });
      // own text, no model connected
      await page.fill("#text", "The effect was significant, t(28) = 2.10, p = .02. A second test gave F(2, 40) = 3.30, p = .047.");
      await page.click("#go");
      await page.waitForFunction(() => document.querySelector("#title").textContent.includes("Pasted"));
      await page.waitForTimeout(300);
      await page.screenshot({ path: path.join(out, `own_text_${name}.png`), fullPage: true });
      // empty submit -> error message
      await page.fill("#text", "");
      await page.click("#go");
      await page.waitForTimeout(200);
      await page.screenshot({ path: path.join(out, `own_empty_${name}.png`), fullPage: false });
    }
    console.log(name, errors.length ? "ERRORS " + errors.join(" | ") : "no console errors");
    await page.close();
  }
  await browser.close();
})();
