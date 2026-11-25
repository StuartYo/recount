// node tools/cover_shot.js -> media/cover.png (1500x1000)
const path = require("path");
const { chromium } = require("playwright-core");
(async () => {
  const browser = await chromium.launch({ executablePath: process.env.CHROME_PATH || "E:/tools/ms-playwright/chromium-1234/chrome-win64/chrome.exe" });
  const page = await browser.newPage({ viewport: { width: 1500, height: 1000 } });
  await page.goto("file:///" + path.resolve(__dirname, "../media/cover.html").split(path.sep).join("/"));
  await page.waitForTimeout(400);
  await page.screenshot({ path: path.resolve(__dirname, "../media/cover.png") });
  await browser.close();
})();
