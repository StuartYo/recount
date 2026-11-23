"use strict";
const $ = (s) => document.querySelector(s);
const FLAGS = new Set(["inconsistent", "decision_error", "grim_error"]);
const FEATURED = "h07";
// Static build (no Python server): saved results are read from api/*.json and own documents are off.
const STATIC = document.documentElement.dataset.static === "1";
let state = { data: null, tab: "prob", open: new Set() };

const fmtP = (p) => {
  if (p == null) return "";
  if (p < 0.001) return p.toExponential(1).replace("e-", "×10⁻").replace(/⁻(\d+)/, (_, d) => "⁻" + d.split("").map((c) => "⁰¹²³⁴⁵⁶⁷⁸⁹"[c]).join(""));
  return p.toFixed(4).replace(/^0/, "");
};
const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

function verdict(r) {
  switch (r.status) {
    case "ok": return ["good", r.kind === "mean" ? "Possible mean" : "Adds up", ""];
    case "inconsistent": return ["bad", "Does not add up", "Same side of .05, wrong value"];
    case "decision_error": return ["bad", "Changes the conclusion", "Recomputed p is on the other side of .05"];
    case "grim_error": return ["bad", "Impossible mean", "No whole-number total gives this mean"];
    case "unchecked": return ["grey", "Not checked", r.note || ""];
    case "unverified_quote": return ["grey", "Not trusted", "Model copied numbers that are not in the text"];
    default: return ["grey", "Could not read", r.note || ""];
  }
}

function highlight(quote, r) {
  let html = esc(quote);
  const nums = r.kind === "mean" ? [r.mean_text, String(r.n)] : [r.stat_text, r.p_text, r.df1, r.df2];
  const seen = new Set();
  for (const n of nums) {
    if (n == null) continue;
    const s = String(n);
    if (seen.has(s)) continue;
    seen.add(s);
    const pat = s.startsWith(".") ? "0?" + s.replace(".", "\\.") : s.replace(".", "\\.");
    html = html.replace(new RegExp("(?<![\\d.>])(" + pat + ")(?![\\d])"), "<mark>$1</mark>");
  }
  return html;
}

function testLabel(r) {
  const name = { t: "t", F: "F", chi2: "χ²", z: "z", r: "r" }[r.test] || r.test;
  if (r.test === "z") return `z = ${r.stat_text}`;
  if (r.test === "F") return `F(${r.df1}, ${r.df2}) = ${r.stat_text}`;
  if (r.df1 == null) return `${name} = ${r.stat_text}`;
  return `${name}(${r.df1}) = ${r.stat_text}`;
}

function cells(r) {
  if (r.kind === "mean") {
    const lo = Math.floor(r.mean * r.n) / r.n, hi = Math.ceil(r.mean * r.n) / r.n;
    const d = (r.mean_text || "").split(".")[1]?.length || 2;
    const rec = r.status === "grim_error" ? `${lo.toFixed(d)} or ${hi.toFixed(d)}<span class="range">possible with n = ${r.n}</span>` : "—";
    return [`M ${esc(r.mean_text)}<span class="range">n = ${r.n}</span>`, rec];
  }
  if (r.p_text == null) return ["", ""];
  const rel = r.p_relation === "=" ? "" : r.p_relation + " ";
  const rep = `${rel}${esc(r.p_text)}`;
  if (r.p_computed == null) return [rep, "—"];
  const span = r.p_low != null && fmtP(r.p_low) !== fmtP(r.p_high) ? `<span class="range">${fmtP(r.p_low)} to ${fmtP(r.p_high)}</span>` : "";
  return [rep, fmtP(r.p_computed) + span];
}

function keyText(r) {
  if (!(state.data.synthetic || state.data.real) || !r.answer_key) return "";
  const planted = r.answer_key !== "ok" && r.answer_key !== "not_in_key";
  const flagged = FLAGS.has(r.status);
  const real = state.data.real;
  let k = r.answer_key === "not_in_key" ? (real ? "Hand-checked key: not a checkable result" : "Answer key: not a result in this report")
    : planted ? (real ? "Hand-checked key: real inconsistency" : "Answer key: planted error")
    : (real ? "Hand-checked key: adds up" : "Answer key: no planted error");
  if (flagged && !planted) k += " (false alarm)";
  if (!flagged && planted && !["unchecked", "unverified_quote", "unreadable"].includes(r.status)) k += " (missed)";
  return k ? `<span class="key">${k}</span>` : "";
}

function detail(r) {
  if (r.kind === "mean")
    return `GRIM check (Brown and Heathers, 2017): with ${r.n} whole-number ratings the total must be a whole number, so the mean can only be a multiple of 1/${r.n}. ${esc(r.mean_text)} × ${r.n} = ${(r.mean * r.n).toFixed(2)}.`;
  if (r.p_computed == null) return esc(r.note || "Nothing to recompute.");
  const rule = r.df_from_rule ? ` Degrees of freedom taken from the caption rule df = ${r.df_from_rule.replace("n", " n").trim()}, computed in code.` : "";
  return `Model copied <code>${esc(testLabel(r))}</code>, <code>p ${esc(r.p_relation)} ${esc(r.p_text)}</code>. Two-sided p for ${esc(testLabel(r))} is ${fmtP(r.p_computed)}; with the statistic rounded to ${(r.stat_text.split(".")[1] || "").length} decimals it can be anywhere from ${fmtP(r.p_low)} to ${fmtP(r.p_high)}.${rule}`;
}

function render() {
  const d = state.data;
  const res = d.results;
  const probs = res.filter((r) => FLAGS.has(r.status));
  $("#n-prob").textContent = probs.length;
  $("#n-all").textContent = res.length;
  const list = state.tab === "prob" ? probs : res;
  $("#t-prob").setAttribute("aria-selected", state.tab === "prob");
  $("#t-all").setAttribute("aria-selected", state.tab === "all");
  const rows = [];
  list.forEach((r) => {
    const idx = res.indexOf(r);
    const [cls, label, sub] = verdict(r);
    const [rep, rec] = cells(r);
    const flag = FLAGS.has(r.status);
    rows.push(`<tr class="row${flag ? " flag" : ""}" data-i="${idx}" tabindex="0" aria-expanded="${state.open.has(idx)}">
      <td class="c-page">${r.page ?? "?"}</td>
      <td class="quote-td"><span class="quote">${highlight(r.quote, r)}</span>${(r.kind === "mean" ? r.mean_text : r.stat_text) == null ? "" : `<span class="readas">Read as ${esc(r.kind === "mean" ? `M = ${r.mean_text}, n = ${r.n}` : `${testLabel(r)}, p ${r.p_relation} ${r.p_text}`)}</span>`}</td>
      <td class="num" data-label="Reported">${rep}</td>
      <td class="num" data-label="Recomputed">${rec}</td>
      <td class="c-v"><span class="v ${cls}">${label}</span>${sub ? `<span class="vnote">${esc(sub)}</span>` : ""}${keyText(r)}</td></tr>`);
    if (state.open.has(idx)) rows.push(`<tr class="detail"><td colspan="5">${detail(r)}</td></tr>`);
  });
  $("#rows").innerHTML = rows.join("");
  const empty = $("#empty");
  empty.hidden = list.length > 0;
  empty.textContent = state.tab === "prob"
    ? (res.length ? `All ${res.length} results add up.` : "No statistical results were found in this document.")
    : "No statistical results were found in this document.";
}

function renderHead() {
  const d = state.data, s = d.summary;
  $("#title").textContent = d.doc.title;
  $("#kicker").innerHTML = d.real
    ? `Real paper ${esc(d.doc.id.toUpperCase())} · ${esc(d.doc.licence)} · <a href="https://doi.org/${esc(d.doc.doi)}" target="_blank" rel="noopener">doi:${esc(d.doc.doi)}</a> · ${esc(d.doc.authors)} (${esc(d.doc.year)}), ${esc(d.doc.journal)}`
    : d.synthetic
    ? `Sample ${esc(d.doc.id.toUpperCase())} · <span class="syn">synthetic report, not a real study</span>`
    : "Your document";
  $("#reader").textContent = `Numbers read by: ${d.reader}`;
  const link = $("#pdflink");
  link.hidden = !d.pdf;
  if (d.pdf) link.href = d.pdf;
  const checked = d.results.filter((r) => !["unchecked", "unverified_quote", "unreadable"].includes(r.status)).length;
  const dec = s.decision_errors;
  $("#verdict").innerHTML = s.flagged
    ? `<b class="bad">${s.flagged}</b> of <b>${checked}</b> checked results do not add up.` +
      `<span class="sub">${dec ? `${dec} of them ${dec === 1 ? "changes" : "change"} whether the result counts as significant.` : "None of them changes whether a result is significant."}` +
      `${s.unverified ? ` ${s.unverified} item${s.unverified === 1 ? " was" : "s were"} not trusted and left out.` : ""}</span>`
    : `<b class="good">${checked}</b> of <b>${checked}</b> checked results add up.` +
      `<span class="sub">Nothing to fix here.${s.unverified ? ` ${s.unverified} item(s) not trusted and left out.` : ""}</span>`;
  if (d.real && d.cover) $("#verdict").innerHTML += `<span class="sub">Real paper: our hand-made key lists ${d.cover.key} results printed with statistic, df and p. Recount read and checked ${d.cover.read} of them; the rest were missed or dropped as not trusted. Results that are not in the list were not seen.</span>`;
  const own = $("#ownside");
  if (!d.pure) {
    $("#sidehead").textContent = "How this document was read";
    $("#claims").innerHTML = "";
    $("#missed").textContent = "";
    const live = !/^No model|^Model unreachable/.test(d.reader);
    $("#sidenote").textContent = live
      ? "A language model copied each result out of the text, one sentence or table row at a time. Code then recomputed every p-value."
      : "No language model is connected, so only results written in the standard APA form, like t(28) = 2.10, p = .045, were read. Results in tables or other wording are skipped.";
    own.hidden = live;
    own.innerHTML = live ? "" : `<p>To read everything, start any OpenAI-compatible server (for example llama.cpp with a small open model) and set <code>RECOUNT_LLM_URL</code> before running <code>python app.py</code>. The README has the exact commands.</p>`;
    return;
  }
  own.hidden = true;
  $("#sidehead").textContent = "Same model, asked to find the errors itself";
  $("#sidenote").textContent = d.real
    ? "We gave the whole paper to the same model and asked it to list the wrong results. Each claim is checked against our hand-made key of this paper."
    : "We gave the whole report to the same model and asked it to list the wrong results. Each claim is checked against the sample's answer key.";
  const V = { right: ["good", "Real error"], wrong: ["bad", "False alarm: this result is fine"],
    not_in_report: ["bad", d.real ? "Not a checkable result in our key" : "No such result in the report"] };
  $("#claims").innerHTML = d.pure.claims.length
    ? d.pure.claims.map((c) => {
        const [cls, label] = V[c.verdict];
        return `<li><div class="what">${esc(c.claim)}</div><p class="why">${esc(c.reason)}</p><span class="v ${cls}">${label}</span></li>`;
      }).join("")
    : `<li><span class="v grey">It reported no errors.</span></li>`;
  $("#missed").innerHTML = d.pure.missed
    ? `It missed <b>${d.pure.missed}</b> ${d.real ? "real" : "planted"} error${d.pure.missed === 1 ? "" : "s"} that Recount checks for.`
    : d.real ? "Our key has no inconsistent result in this paper for it to miss." : "There were no planted errors for it to miss.";
}

async function check(body, label) {
  const btn = $("#go");
  $("#kicker").textContent = label;
  $("#rows").innerHTML = `<tr><td colspan="5" class="empty">Reading the document and recomputing…</td></tr>`;
  btn.disabled = true;
  try {
    if (STATIC && !body.sample) throw new Error("This hosted copy only shows the saved sample runs. To check your own report, run Recount on your computer (see the README).");
    const r = STATIC ? await fetch(`api/check/${body.sample}.json`)
      : await fetch("api/check", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
    const data = await r.json();
    if (!r.ok) throw new Error(data.error || "Something went wrong.");
    state = { data, tab: data.summary.flagged ? "prob" : "all", open: new Set() };
    renderHead();
    render();
    $("#ownnote").textContent = "";
    $("#ownnote").classList.remove("err");
    return true;
  } catch (e) {
    $("#ownnote").textContent = e.message === "Failed to fetch" ? "The demo server is not answering. Is app.py still running?" : e.message;
    $("#ownnote").classList.add("err");
    if (state.data) { renderHead(); render(); }
    return false;
  } finally {
    btn.disabled = false;
  }
}

function selectSample(id) {
  document.querySelectorAll(".samples button").forEach((b) => b.setAttribute("aria-current", b.dataset.id === id));
  $("#pick").value = id;
  history.replaceState(null, "", "#" + id);
  check({ sample: id }, `Loading sample ${id.toUpperCase()}…`);
}

async function init() {
  const r = await fetch(STATIC ? "api/samples.json" : "api/samples");
  const { samples } = await r.json();
  const groups = { holdout: "Held-out set (run once)", real2: "Real papers, second set (key frozen first, run once)",
    real: "Real papers, first set (open access, CC BY)", dev: "Development set" };
  let html = "", opts = "";
  for (const g of ["holdout", "real2", "real", "dev"]) {
    if (!samples.some((x) => x.set === g)) continue;
    html += `<li class="grp">${groups[g]}</li>`;
    for (const s of samples.filter((x) => x.set === g)) {
      html += `<li><button data-id="${s.id}"><span>${esc(s.title)}</span><span class="sid">${s.id.toUpperCase()}</span></button></li>`;
      opts += `<option value="${s.id}">${s.id.toUpperCase()} · ${esc(s.title)}</option>`;
    }
  }
  $("#samples").innerHTML = html;
  $("#pick").innerHTML = opts;
  $("#samples").addEventListener("click", (e) => {
    const b = e.target.closest("button[data-id]");
    if (b) selectSample(b.dataset.id);
  });
  $("#pick").addEventListener("change", (e) => selectSample(e.target.value));
  $("#t-prob").onclick = () => { state.tab = "prob"; render(); };
  $("#t-all").onclick = () => { state.tab = "all"; render(); };
  const toggle = (tr) => {
    const i = +tr.dataset.i;
    state.open.has(i) ? state.open.delete(i) : state.open.add(i);
    render();
  };
  $("#rows").addEventListener("click", (e) => { const tr = e.target.closest("tr.row"); if (tr) toggle(tr); });
  $("#rows").addEventListener("keydown", (e) => {
    const tr = e.target.closest("tr.row");
    if (tr && (e.key === "Enter" || e.key === " ")) { e.preventDefault(); toggle(tr); }
  });
  $("#file").addEventListener("change", (e) => {
    const f = e.target.files[0];
    $("#fname").textContent = f ? f.name : "No file chosen";
  });
  $("#own").addEventListener("submit", async (e) => {
    e.preventDefault();
    const f = $("#file").files[0], text = $("#text").value.trim();
    if (!f && !text) {
      $("#ownnote").textContent = "Choose a PDF or paste some text first.";
      $("#ownnote").classList.add("err");
      return;
    }
    document.querySelectorAll(".samples button").forEach((b) => b.setAttribute("aria-current", "false"));
    if (f) {
      if (f.size > 15 * 1024 * 1024) { $("#ownnote").textContent = "That file is larger than 15 MB."; $("#ownnote").classList.add("err"); return; }
      const b64 = await new Promise((ok) => { const fr = new FileReader(); fr.onload = () => ok(fr.result.split(",")[1]); fr.readAsDataURL(f); });
      check({ pdf_base64: b64, name: f.name }, `Reading ${f.name}…`);
    } else {
      check({ text }, "Reading pasted text…");
    }
  });
  window.addEventListener("hashchange", () => {
    const id = location.hash.slice(1);
    if (samples.some((s) => s.id === id)) selectSample(id);
  });
  if (STATIC) $("#ownnote").textContent = "Hosted copy: saved sample runs only. Run Recount locally to check your own report.";
  const start = location.hash.slice(1);
  selectSample(samples.some((s) => s.id === start) ? start : FEATURED);
}
init();
