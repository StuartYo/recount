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

// Long snippets (PDF text that lost its spaces, merged columns) are cut to a window around the copied numbers.
const WINDOW = 110;
function clip(quote, r) {
  if (!quote || quote.length <= WINDOW) return [quote, false];
  const first = String(r.kind === "mean" ? r.mean_text : r.stat_text ?? "");
  let at = first ? quote.indexOf(first) : -1;
  // the copied statistic can appear more than once; prefer the place followed by its p
  if (first && r.p_text) {
    let i = at;
    while (i >= 0) {
      const j = quote.indexOf(r.p_text, i);
      if (j >= 0 && j - i < 60) { at = i; break; }
      i = quote.indexOf(first, i + 1);
    }
  }
  if (at < 0) at = 0;
  const pAt = r.p_text ? quote.indexOf(r.p_text, at) : -1;
  const end = pAt >= 0 && pAt - at < 60 ? pAt + r.p_text.length : at + first.length;
  const cut = (i, dir) => {   // move to the nearest comma, semicolon or space
    for (let k = 0; k < 25 && i > 0 && i < quote.length; k++, i += dir) if (/[\s,;(]/.test(quote[i])) return dir < 0 ? i + 1 : i;
    return i;
  };
  const a = Math.max(0, cut(Math.max(0, at - 45), -1));
  // stop at the first comma, semicolon or full stop after the copied numbers
  const stop = quote.slice(end, end + 40).search(/[,;)]|\.(?!\d)/);
  const b = stop >= 0 ? end + stop + 1 : Math.min(quote.length, cut(Math.min(quote.length, end + 30), 1));
  return [(a > 0 ? "…" : "") + quote.slice(a, b).trim() + (b < quote.length ? "…" : ""), true];
}

// allow line breaks after "=" and "," in text that lost its spaces, never inside a marked number
const brk = (t) => esc(t).replace(/([=,;])(?!\s)/g, "$1<wbr>");

function highlight(fullQuote, r) {
  const [quote] = clip(fullQuote, r);
  // Mark each copied number once, at the place that belongs to this result: the statistic first,
  // then df just before it and p just after it (a long snippet can hold the same number many times).
  const pat = (s) => new RegExp("(?<![\d.>])(" + (s.startsWith(".") ? "0?" + s.replace(".", "\.") : s.replace(".", "\.")) + ")(?![\d])", "g");
  const find = (s, lo, hi) => {
    const re = pat(s);
    let m;
    while ((m = re.exec(quote))) if (m.index >= lo && m.index < hi) return [m.index, m.index + m[0].length];
    return null;
  };
  const first = r.kind === "mean" ? r.mean_text : r.stat_text;
  const marks = [];
  const anchor = first != null ? find(String(first), 0, quote.length) : null;
  if (anchor) marks.push(anchor);
  const at = anchor ? anchor[0] : 0;
  const rest = r.kind === "mean" ? [[r.n, at - 80, at + 80]]
    : [[r.df1, at - 40, at], [r.df2, at - 40, at], [r.p_text, at, at + 120]];
  for (const [n, lo, hi] of rest) {
    if (n == null) continue;
    const hit = find(String(n), Math.max(0, lo), hi) || (anchor ? null : find(String(n), 0, quote.length));
    if (hit && !marks.some(([x, y]) => hit[0] < y && x < hit[1])) marks.push(hit);
  }
  marks.sort((x, y) => x[0] - y[0]);
  let html = "", pos = 0;
  for (const [x, y] of marks) { html += brk(quote.slice(pos, x)) + "<mark>" + esc(quote.slice(x, y)) + "</mark>"; pos = y; }
  return html + brk(quote.slice(pos));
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
  if (!flagged && !planted) return "";   // the verdict already says it adds up
  return k ? `<span class="key">${k}</span>` : "";
}

function readBy(r) {
  if (r.source === "rules") return "APA rule read it as";
  if (r.source === "model") return "Model copied it as";
  return "Read as";
}

// What the model returned for this row, rebuilt from the copied strings (the saved replay keeps them as printed).
function modelJson(r) {
  if (r.source !== "model") return "";
  const o = r.kind === "mean" ? { kind: "mean", mean: r.mean_text, n: r.n_text ?? String(r.n) }
    : { kind: "test", test: r.test, stat: r.stat_text, df1: r.df1_text ?? (r.df_from_rule ? undefined : r.df1 == null ? undefined : String(r.df1)),
        df2: r.df2_text ?? (r.df2 == null ? undefined : String(r.df2)), df_rule: r.df_from_rule || undefined, p: `${r.p_relation} ${r.p_text}` };
  return `<span class="mj">Model output for this snippet: <code>${esc(JSON.stringify(o))}</code></span>`;
}

function detail(r) {
  const [, cut] = clip(r.quote, r);
  return detailText(r) + modelJson(r) + (cut ? `<span class="mj">Whole snippet as extracted from the PDF (${r.quote.length} characters): <span class="full">${esc(r.quote)}</span></span>` : "");
}

function detailText(r) {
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
  const rows = [], said = new Set();
  list.forEach((r) => {
    const idx = res.indexOf(r);
    let [cls, label, sub] = verdict(r);
    if (sub && cls === "grey") { if (said.has(sub)) sub = "same reason as above"; else said.add(sub); }
    const [rep, rec] = cells(r);
    const flag = FLAGS.has(r.status);
    rows.push(`<tr class="row${flag ? " flag" : ""}" data-i="${idx}" tabindex="0" aria-expanded="${state.open.has(idx)}">
      <td class="c-page">${r.page ?? "?"}</td>
      <td class="quote-td"><span class="quote">${highlight(r.quote, r)}</span>${(r.kind === "mean" ? r.mean_text : r.stat_text) == null ? "" : `<span class="readas">${readBy(r)} ${esc(r.kind === "mean" ? `M = ${r.mean_text}, n = ${r.n}` : `${testLabel(r)}, p ${r.p_relation} ${r.p_text}`)}</span>`}</td>
      <td class="num" data-label="Reported">${rep}</td>
      <td class="num" data-label="Recomputed">${rec}</td>
      <td class="c-v">${flag ? pScale(r) : ""}<span class="v ${cls}">${label}</span>${sub ? `<span class="vnote">${esc(sub)}</span>` : ""}${keyText(r)}</td></tr>`);
    if (state.open.has(idx)) rows.push(`<tr class="detail"><td colspan="5">${detail(r)}</td></tr>`);
  });
  $("#rows").innerHTML = rows.join("");
  const empty = $("#empty");
  empty.hidden = list.length > 0;
  empty.innerHTML = state.tab === "prob"
    ? (res.length ? `Nothing flagged: every checked result adds up. See <a href="#h07">a report with an error (H07)</a> or <a href="#s05">a real paper (S05)</a>.` : "No statistical results were found in this document.")
    : "No statistical results were found in this document.";
}

// Before and after: what the APA rules alone read, and what the model added on top, as one bar.
function readingStrip(res) {
  const ok = (r) => !["unchecked", "unverified_quote", "unreadable"].includes(r.status);
  const rules = res.filter((r) => r.source === "rules" && ok(r)), model = res.filter((r) => r.source === "model" && ok(r));
  const n = rules.length + model.length;
  if (!n) return "";
  const fl = (xs) => xs.filter((r) => FLAGS.has(r.status)).length;
  const seg = (cls, xs) => xs.length ? `<span class="rb-seg ${cls}" style="flex:${xs.length}"><b>${xs.length}</b></span>` : "";
  return `<div class="rb"><div class="rb-h">Who read the ${n} checked results</div>` +
    `<div class="rb-bar">${seg("rules", rules)}${seg("model", model)}</div>` +
    `<div class="rb-k"><span><i class="sw rules"></i>APA rules alone: <b>${rules.length}</b> read, ${fl(rules)} flagged</span>` +
    `<span><i class="sw model"></i>Added by the model: <b>${model.length}</b> read, ${fl(model)} flagged</span></div></div>`;
}

// p-value scale, log axis from .001 to 1: reported (open) and recomputed (filled); red when they sit on opposite sides of .05
function pScale(r) {
  if (r.kind !== "test" || r.p_computed == null || r.p_reported == null) return "";
  if (Math.max(r.p_reported, r.p_computed) < 0.001) return "";
  const lo = Math.log10(0.0007), hi = Math.log10(1.25);
  const x = (p) => Math.max(0, Math.min(100, (Math.log10(Math.max(p, 1e-9)) - lo) / (hi - lo) * 100));
  const cross = r.status === "decision_error";
  const a = x(r.p_reported), b = x(r.p_computed);
  const tick = (p, t) => `<span class="ps-t" style="left:${x(p)}%"></span><span class="ps-tl" style="left:${x(p)}%">${t}</span>`;
  return `<span class="ps${cross ? " cross" : ""}" role="img" aria-label="reported p ${esc(r.p_text)}, recomputed ${fmtP(r.p_computed)}, log scale with a line at .05">` +
    `<span class="ps-axis"></span>${tick(0.001, ".001")}${tick(0.01, ".01")}<span class="ps-05" style="left:${x(0.05)}%"></span><span class="ps-tl s05" style="left:${x(0.05)}%">.05</span>${tick(1, "1")}` +
    `<span class="ps-link" style="left:${Math.min(a, b)}%;width:${Math.abs(a - b)}%"></span>` +
    `<span class="ps-dot rec" style="left:${b}%"></span><span class="ps-dot rep" style="left:${a}%"></span></span>`;
}

// Recount and the same model on its own, scored against the same answer key
function scoreboard(d) {
  if (!d.pure || d.key_errors == null) return "";
  const flagged = d.results.filter((r) => FLAGS.has(r.status));
  const planted = (r) => r.answer_key && r.answer_key !== "ok" && r.answer_key !== "not_in_key";
  const caught = Math.min(flagged.filter(planted).length, d.key_errors);
  const rc = [caught, flagged.length - flagged.filter(planted).length, d.key_errors - caught];
  const right = d.pure.claims.filter((c) => c.verdict === "right").length;
  const pm = [right, d.pure.claims.length - right, d.pure.missed];
  const row = (label, i, bad) => `<tr><th scope="row">${label}</th><td class="${bad && rc[i] ? "b" : ""}">${rc[i]}</td><td class="${bad && pm[i] ? "b" : ""}">${pm[i]}</td></tr>`;
  return `<table class="sb"><caption>${d.key_errors} ${d.real ? "real error" : "planted error"}${d.key_errors === 1 ? "" : "s"} in the ${d.real ? "hand-made key" : "answer key"}</caption>` +
    `<thead><tr><th></th><th scope="col">Recount</th><th scope="col">Model alone</th></tr></thead><tbody>` +
    row("Errors caught", 0, false) + row("False alarms", 1, true) + row("Errors missed", 2, true) + `</tbody></table>`;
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
      `<span class="sub">Nothing to fix here.${s.unverified ? ` ${s.unverified} item${s.unverified === 1 ? " was" : "s were"} not trusted and left out.` : ""} <a href="#h07">See a report with an error (H07)</a> · <a href="#s05">See a real paper (S05)</a></span>`;
  $("#verdict").innerHTML += readingStrip(d.results);
  if (d.real && d.cover) $("#verdict").innerHTML += `<span class="sub">Real paper: our hand-made key lists ${d.cover.key} results printed with statistic, df and p. Recount read and checked ${d.cover.read} of them; the rest were missed or dropped as not trusted. Results that are not in the list were not seen.</span>`;
  const own = $("#ownside");
  if (!d.pure) {
    $("#sidehead").textContent = "How this document was read";
    $("#score").innerHTML = "";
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
  $("#sidehead").textContent = "Recount against the same model finding errors on its own";
  $("#score").innerHTML = scoreboard(d);
  $("#sidenote").textContent = d.real
    ? "We also gave the whole paper to the same model and asked it to list the wrong results. Its claims, checked against our key:"
    : "We also gave the whole report to the same model and asked it to list the wrong results. Its claims, checked against the answer key:";
  const V = { right: ["good", "Real error"], wrong: ["bad", "False alarm: this result is fine"],
    not_in_report: ["bad", d.real ? "Not a checkable result in our key" : "No such result in the report"] };
  $("#claims").innerHTML = d.pure.claims.length
    ? d.pure.claims.map((c) => {
        const [cls, label] = V[c.verdict];
        return `<li><div class="what">${esc(c.claim)}</div><p class="why">${esc(c.reason)}</p><span class="v ${cls}">${label}</span></li>`;
      }).join("")
    : `<li><span class="v grey">It reported no errors.</span></li>`;
  $("#missed").innerHTML = "";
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
  const cur = document.querySelector(`.samples button[data-id="${id}"]`);
  if (cur) cur.closest("details").open = true;
  $("#pick").value = id;
  history.replaceState(null, "", "#" + id);
  check({ sample: id }, `Loading sample ${id.toUpperCase()}…`);
}

async function init() {
  const r = await fetch(STATIC ? "api/samples.json" : "api/samples");
  const { samples } = await r.json();
  const groups = {
    holdout: ["Synthetic, held-out set", "planted errors, run once"],
    real2: ["Real papers, second set", "CC BY; answer key frozen before the one run"],
    real: ["Real papers, first set", "CC BY; run once"],
    dev: ["Synthetic, development set", "used while building"] };
  const openAt = new Set(["holdout", "real2"]);
  let html = "", opts = "";
  for (const g of ["holdout", "real2", "real", "dev"]) {
    const xs = samples.filter((x) => x.set === g);
    if (!xs.length) continue;
    html += `<details class="grp" data-set="${g}"${openAt.has(g) ? " open" : ""}><summary><span class="g-t">${groups[g][0]}</span><span class="g-n">${xs.length}</span><span class="g-s">${groups[g][1]}</span></summary><ul>`;
    opts += `<optgroup label="${groups[g][0]}">`;
    for (const s of xs) {
      html += `<li><button data-id="${s.id}" title="${esc(s.title)}"><span class="s-t">${esc(s.title)}</span><span class="sid">${s.id.toUpperCase()}</span></button></li>`;
      opts += `<option value="${s.id}">${s.id.toUpperCase()} · ${esc(s.title)}</option>`;
    }
    html += "</ul></details>";
    opts += "</optgroup>";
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
  if (STATIC) {
    $("#own").hidden = true;
    document.querySelector(".own-top").hidden = true;
    $("#ownstatic").hidden = false;
  }
  const start = location.hash.slice(1);
  selectSample(samples.some((s) => s.id === start) ? start : FEATURED);
}
init();
