// Check the static build: node tools/shoot_static.js <outdir> [url]
const path = require("path");
const { chromium } = require("playwright-core");
const out = process.argv[2];
const base = process.argv[3] || "http://127.0.0.1:8766/";
(async () => {
  const browser = await chromium.launch({ executablePath: process.env.CHROME_PATH || "E:/tools/ms-playwright/chromium-1234/chrome-win64/chrome.exe" });
  for (const [name, w, h] of [["1440", 1440, 900], ["390", 390, 844]]) {
    const page = await browser.newPage({ viewport: { width: w, height: h } });
    const errors = [];
    page.on("pageerror", (e) => errors.push(e.message));
    page.on("console", (m) => m.type() === "error" && errors.push(m.text()));
    await page.goto(base);
    await page.waitForSelector("tr.row");
    await page.waitForTimeout(300);
    await page.screenshot({ path: path.join(out, `static_h07_${name}.png`), fullPage: false });
    await page.fill("#text", "t(28) = 2.10, p = .02");
    await page.click("#go");
    await page.waitForTimeout(300);
    const note = await page.textContent("#ownnote");
    const pdf = await page.evaluate(async () => (await fetch(document.querySelector("#pdflink").href)).status);
    console.log(name, "note:", note.trim(), "| pdf status", pdf, errors.length ? "ERRORS " + errors.join(" | ") : "| no console errors");
    await page.close();
  }
  await browser.close();
})();
