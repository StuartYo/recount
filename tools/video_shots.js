// Still frames for the demo video: app at 125% zoom (1536x768 CSS px -> 1920x960) and title cards.
// node tools/video_shots.js <outdir>
// The app must be running on :8765 with RECOUNT_LLM_URL set (live PDF upload and paste use the local model).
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
    await page.waitForFunction((t) => document.querySelector("#title").textContent.includes(t), text, { timeout: 60000 });
    // PDF text that lost its spaces would otherwise push the Recomputed and Verdict columns off screen
    await page.addStyleTag({ content: ".quote { overflow-wrap: anywhere; }" });
    await page.waitForTimeout(300);
  };
  // find the result row whose text includes `needle`, scroll it to the middle and ring it
  const ringRow = async (needle, id) => {
    const found = await page.evaluate(([n, id]) => {
      const r = [...document.querySelectorAll("#rows tr.row")].find((t) => t.textContent.includes(n));
      if (!r) return null;
      r.id = id;
      r.scrollIntoView({ block: "center" });
      return r.innerText.replace(/\s+/g, " ");
    }, [needle, id]);
    if (!found) throw new Error("row not found: " + needle);
    console.log(id + ": " + found);
    await page.addStyleTag({ content: `#${id} td { box-shadow: inset 0 4px 0 #B3261E, inset 0 -4px 0 #B3261E; } #${id} td:first-child { box-shadow: inset 4px 4px 0 #B3261E, inset 0 -4px 0 #B3261E; } #${id} td:last-child { box-shadow: inset -4px 4px 0 #B3261E, inset 0 -4px 0 #B3261E; }` });
  };
  const verdict = async () => console.log("verdict: " + (await page.textContent("#verdict")).replace(/\s+/g, " "));

  await load("h07", "Seat");
  await ringRow("2.58", "h07row");
  await page.mouse.move(1500, 700);
  await page.evaluate(() => window.scrollTo(0, 0));
  await shot("02_h07_row");
  await load("h07", "Seat");
  console.log("side: " + (await page.textContent("#side")).replace(/\s+/g, " "));
  await ring("#score");
  await shot("03_h07_side");
  await load("h07", "Seat");
  await page.click("#rows tr.row.flag");
  await page.waitForTimeout(200);
  await ring("#rows tr.detail");
  await shot("06_h07_detail");

  // real paper, second set: F(1, 69) = 16.96, p < .0001 recomputes to .00010
  await load("s05", "Inducing sad recognition bias");
  await verdict();
  await ring(".rb");
  await page.mouse.move(1500, 700);
  await shot("04_win_s05_bar");
  await load("s05", "Inducing sad recognition bias");
  await ringRow("16.96", "win");
  await page.mouse.move(1500, 700);
  await shot("05_win_s05");

  // real paper, second set: one-tailed t tests flagged (false alarms)
  await load("s03", "Bystanders");
  await verdict();
  await ringRow("p = .984", "onesided");
  await page.mouse.move(1500, 700);
  await shot("16_fail_s03");

  // your own document, read live by the local model (union mode)
  await load("h07", "Seat");
  await page.setInputFiles("#file", path.resolve(__dirname, "../data/real/r03.pdf"));
  await ring("#own");
  await shot("11_own_form");
  const t0 = Date.now();
  await page.click("#go");
  await page.waitForFunction(() => document.querySelector("#title").textContent.includes("r03.pdf"), null, { timeout: 300000 });
  console.log("live PDF read in", ((Date.now() - t0) / 1000).toFixed(1), "s");
  await page.waitForTimeout(300);
  await verdict();
  console.log("reader: " + (await page.textContent("#reader")));
  const flags = await page.$$eval("#rows tr.row.flag", (rs) => rs.map((r) => r.innerText.replace(/\s+/g, " ")));
  console.log("r03 flagged rows: " + JSON.stringify(flags));
  await page.mouse.move(1500, 700);
  await page.evaluate(() => window.scrollTo(0, 0));
  await page.waitForTimeout(150);
  await ring(".dochead");
  await shot("12_own_pdf");
  if (flags.length) {
    await page.addStyleTag({ content: ".dochead { outline: none; }" });
    await page.evaluate(() => { const r = document.querySelector("#rows tr.row.flag"); r.id = "ownflag"; r.scrollIntoView({ block: "center" }); });
    await ring("#ownflag");
    await shot("12b_own_pdf_flag");
  }

  await load("h07", "Seat");
  await page.fill("#text", "The interaction was reliable (r = .36, df = 48, p = .010); a simple-effects test at the high level gave a t statistic of 2.58 on 38 degrees of freedom (p = .006).");
  await page.click("#go");
  await page.waitForFunction(() => document.querySelector("#title").textContent.includes("Pasted"), null, { timeout: 120000 });
  await page.waitForTimeout(300);
  await verdict();
  await page.mouse.move(1500, 700);
  await page.evaluate(() => window.scrollTo(0, 0));
  await ring(".tablewrap");
  await shot("13_own_paste");

  for (const id of ["problem", "how", "real", "synth", "end"]) {
    await page.goto(cards + "?c=" + id + "#" + id);
    await page.waitForTimeout(300);
    const over = await page.evaluate(() => {
      const c = document.querySelector(".card.on");
      const box = c.getBoundingClientRect();
      return [...c.querySelectorAll("*")].filter((e) => { const b = e.getBoundingClientRect(); return b.right > box.right - 8 || b.bottom > box.bottom - 8 || e.scrollWidth > e.clientWidth + 1; }).map((e) => e.tagName + "." + e.className);
    });
    if (over.length) console.log("card " + id + " overflow: " + over.join(", "));
    await shot("card_" + id);
  }
  await browser.close();
  console.log("done");
})();
