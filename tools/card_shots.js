// Re-shoot only the title cards: node tools/card_shots.js <outdir> [ids...]
const path = require("path");
const { chromium } = require("playwright-core");
const out = process.argv[2];
const ids = process.argv.slice(3);
const cards = "file:///" + path.resolve(__dirname, "../media/cards.html").split(path.sep).join("/");
(async () => {
  const browser = await chromium.launch({ executablePath: process.env.CHROME_PATH || "E:/tools/ms-playwright/chromium-1234/chrome-win64/chrome.exe" });
  const page = await browser.newPage({ viewport: { width: 1536, height: 768 }, deviceScaleFactor: 1.25 });
  for (const id of ids) {
    await page.goto(cards + "?c=" + id + "#" + id);
    await page.waitForTimeout(300);
    await page.screenshot({ path: path.join(out, "card_" + id + ".png") });
  }
  await browser.close();
})();
