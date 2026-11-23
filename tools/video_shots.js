// Still frames for the demo video: app at 125% zoom (1536x768 CSS px -> 1920x960) and title cards.
// node tools/video_shots.js <outdir>
const path = require("path");
const { chromium } = require("playwright-core");
const out = process.argv[2];
const base = "http://127.0.0.1:8765/";
const cards = "file:///" + path.resolve(__dirname, "../media/cards.html").replace(/\\/g, "/");
const RING = "outline: 4px solid #B3261E; outline-offset: 4px; border-radius: 6px;";

(async () => {
  const browser = await chromium.launch({ executablePath: process.env.CHROME_PATH || "E:/tools/ms-playwright/chromium-1234/chrome-win64/chrome.exe" });
  const page = await browser.newPage({ viewport: { width: 1536, height: 768 }, deviceScaleFactor: 1.25 });
  const shot = (name) => page.screenshot({ path: path.join(out, name + ".png") });
  const ring = (sel) => page.addStyleTag({ content: `${sel} { ${RING} }` });
  const load = async (id, text) => {
    await page.goto(base + "?v=" + id + "-" + Date.now() + "#" + id);
    await page.waitForFunction((t) => document.querySelector("#title").textContent.includes(t), text);
    await page.waitForTimeout(300);
  };

  await load("h07", "Seat");
  await shot("01_h07");
  await ring("#rows tr.row:nth-of-type(2)");
  await shot("02_h07_row");
  await load("h07", "Seat");
  await ring("#side");
  await shot("03_h07_side");
  await load("h07", "Seat");
  await page.click("#rows tr.row:nth-of-type(2)");
  await page.waitForTimeout(200);
  await ring("#rows tr.detail");
  await shot("06_h07_detail");
  await load("h04", "Peer");
  await page.click("#t-all");
  await page.waitForTimeout(200);
  await page.evaluate(() => { const r = [...document.querySelectorAll("#rows tr.row")].find((t) => t.textContent.includes("Read as t(28) = .37")); r.id = "falsealarm"; r.scrollIntoView({ block: "center" }); });
  await ring("#falsealarm");
  await shot("08_h04_fail");
  await load("h08", "Break");
  await ring("#verdict");
  await shot("09_h08_clean");
  await load("h07", "Seat");
  await page.fill("#text", "The effect was significant, t(28) = 2.10, p = .02. A second test gave F(2, 40) = 3.30, p = .047.");
  await page.click("#go");
  await page.waitForFunction(() => document.querySelector("#title").textContent.includes("Pasted"));
  await page.waitForTimeout(300);
  await page.mouse.move(1500, 700);
  await page.evaluate(() => window.scrollTo(0, 0));
  await page.waitForTimeout(150);
  await ring(".tablewrap");
  await shot("10_own");
  for (const id of ["problem", "how", "results", "end"]) {
    await page.goto(cards + "?c=" + id + "#" + id);
    await page.waitForTimeout(300);
    await shot("card_" + id);
  }
  await browser.close();
  console.log("done");
})();
