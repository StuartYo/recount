"""Score every system on the SYNTHETIC evaluation sets (and the real papers, via score_real).
Writes results_posthoc.json / .md by default; results.json / .md are the frozen first-run scores (see main()).

Systems (the first three share the same recomputation code):
  oracle   perfect extraction typed from the answer key: tests the checker alone
  recount  language-model extraction (saved replay) + checker      <- the product
  rules    regular expressions for one fixed APA style + checker  (statcheck-like baseline)
  union    rules first, the model (same saved replay) reads only what the rules left; rules win ties
  pure     the same language model asked to find the errors by itself, no checker (control)

A result counts as flagged when the system marks it inconsistent, decision error or GRIM error.
Sets: dev (data/corpus, used while building), holdout (data/holdout, run once after freeze) and
holdout2 (data/holdout2, made by a separate script after the real-paper test, run once after freeze).
Statistics are matched without their sign (a model may copy "-0.62" or "0.62").
"""
import json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from recount import extract as ex, analyze as an
from recount.pdf import read_pages

SETS = {"dev": ROOT / "data" / "corpus", "holdout": ROOT / "data" / "holdout", "holdout2": ROOT / "data" / "holdout2"}
REPLAY = ROOT / "data" / "replay"
FLAG = an.FLAGS
NAMES = {"oracle": "Checker alone, perfect extraction (upper bound)",
         "recount": "Recount: model copies numbers, code recomputes",
         "rules": "APA-only regex + same checker (statcheck-like)",
         "union": "Union: regex first, model reads only what the regex missed",
         "pure": "Same model asked to find the errors itself"}


def num(x):
    try:
        return round(float(str(x).strip().lstrip("=<> ").strip()), 3)
    except (TypeError, ValueError):
        return None


def key_truth(t):
    if t["test"] == "grim":
        return ("mean", num(t["mean"]), int(t["n"]))
    return ("test", abs(num(t["stat"])), num(t["p_reported"]))


def key_res(r):
    if r.get("kind") == "mean":
        return ("mean", num(r.get("mean")), int(r.get("n") or 0))
    st = num(r.get("stat"))
    return ("test", None if st is None else abs(st), num(r.get("p_reported")))


def oracle_raw(truth):
    raw = []
    for t in truth:
        if t["test"] == "grim":
            raw.append({"kind": "mean", "mean": f"{t['mean']:.2f}", "n": str(t["n"]), "quote": t["quote"]})
            continue
        if "stat_text" in t:   # second holdout set: numbers kept exactly as printed
            raw.append({"kind": "test", "test": t["test"], "stat": t["stat_text"].lstrip("-"),
                        "df1": None if t["df1"] is None else str(t["df1"]),
                        "df2": None if t["df2"] is None else str(t["df2"]),
                        "p": f"{t['p_rel']} {t['p_text']}", "quote": t["quote"]})
            continue
        stat = f"{t['stat']:.2f}".lstrip("0") if t["test"] == "r" else f"{t['stat']:.2f}"
        if t.get("style") == "table_mt":   # df is not printed in the row; the caption gives df = 2n - 2
            raw.append({"kind": "test", "test": "t", "stat": stat, "df1": None, "df2": None,
                        "n": str((t["df1"] + 2) // 2), "df_rule": "2n - 2",
                        "p": f"= {t['p_reported']:.3f}".replace(" 0.", " ."), "quote": t["quote"]})
            continue
        raw.append({"kind": "test", "test": t["test"], "stat": stat,
                    "df1": None if t["df1"] is None else str(t["df1"]),
                    "df2": None if t["df2"] is None else str(t["df2"]),
                    "p": f"{t.get('p_rel', '=')} {t['p_reported']:.3f}".replace(" 0.", " ."),
                    "quote": t["quote"]})
    return raw


def flagged_keys(system, which, doc, pages, truth, replays):
    """Return {key: flagged?} for everything the system reported."""
    if system == "pure":
        out = {}
        for e in replays["pure"][doc]["errors"]:
            k = ("mean", num(e.get("mean")), int(num(e.get("n")) or 0)) if e.get("kind") == "mean" \
                else ("test", num(e.get("stat")), num(e.get("p")))
            out[k] = True
        return out, None
    if system == "oracle":
        raw = oracle_raw(truth)
    elif system == "recount":
        raw = replays["extract"][doc]
    elif system == "union":
        raw = ex.extract_union(pages, replay=replays["extract"][doc])
    else:
        raw = ex.extract_rules(pages)
    res = an.analyze(raw, pages)
    out = {}
    for r in res:
        if r["status"] in ("unreadable", "unverified_quote"):
            continue
        k = key_res(r)
        out[k] = out.get(k, False) or r["status"] in FLAG
    return out, res


def score(system, which, replays):
    folder = SETS[which]
    docs = [m["id"] for m in json.loads((folder / "manifest.json").read_text())]
    tp = fp = fn = dec_tp = dec_all = found = total = unverified = 0
    for doc in docs:
        truth = json.loads((folder / f"{doc}.truth.json").read_text(encoding="utf8"))
        pages = read_pages(str(folder / f"{doc}.pdf"))
        got, res = flagged_keys(system, which, doc, pages, truth, replays)
        if res is not None:
            unverified += sum(r["status"] in ("unreadable", "unverified_quote") for r in res)
        tkeys = set()
        for t in truth:
            k = key_truth(t)
            tkeys.add(k)
            total += 1
            found += k in got
            err = t["label"] != "ok"
            hit = got.get(k, False)
            tp += err and hit
            fn += err and not hit
            fp += (not err) and hit
            if t["label"] == "decision_error":
                dec_all += 1
                dec_tp += hit
        fp += sum(1 for k, v in got.items() if v and k not in tkeys)   # flags on things that do not exist
    prec = tp / (tp + fp) if tp + fp else None
    rec = tp / (tp + fn) if tp + fn else None
    return {"system": system, "name": NAMES[system], "true_positive": tp, "false_positive": fp,
            "false_negative": fn, "precision": None if prec is None else round(prec, 3),
            "recall": None if rec is None else round(rec, 3),
            "results_read": None if system == "pure" else f"{found}/{total}",
            "decision_errors_caught": f"{dec_tp}/{dec_all}", "dropped_as_unverified": unverified}


def run(which):
    rp = {}
    for kind in ("extract", "pure"):
        f = REPLAY / f"{kind}_{which}.json"
        rp[kind] = json.loads(f.read_text(encoding="utf8"))["docs"] if f.exists() else None
    meta = json.loads((REPLAY / f"extract_{which}.json").read_text(encoding="utf8"))["meta"] \
        if rp["extract"] else None
    systems = [score(s, which, rp) for s in ("oracle", "recount", "rules", "pure", "union")
               if not (s in ("recount", "union", "pure") and rp["pure" if s == "pure" else "extract"] is None)]
    m = json.loads((SETS[which] / "manifest.json").read_text())
    return {"documents": len(m), "results": sum(x["results"] for x in m),
            "injected_errors": sum(x["errors"] for x in m), "model": meta, "systems": systems}


def fmt(x):
    return "n/a" if x is None else f"{x:.2f}"


POSTHOC_NOTE = ("POST-HOC FIX, AFTER THE HOLDOUT WAS SCORED. Same saved model outputs as the frozen run "
                "(data/replay), scored with code changed after that run. The frozen scores stay in "
                "results.json and results.md and are not replaced by these.")


def _commit():
    import subprocess
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True,
                              text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def main(argv=None):
    """Writes <out>.json and <out>.md (default results_posthoc). results.json / results.md hold the
    frozen scores from the first run of each set; they are only written with --out results --frozen."""
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="results_posthoc")
    ap.add_argument("--fix", default="", help="what changed since the frozen run (written into the file)")
    ap.add_argument("--frozen", action="store_true", help="allow writing results.json / results.md")
    a = ap.parse_args(argv)
    if a.out == "results" and not a.frozen:
        raise SystemExit("results.json / results.md hold the frozen scores. Use another --out name.")
    out = {"note": "All documents are SYNTHETIC reports written for testing, with known injected errors.",
           "sets": {w: run(w) for w in SETS if (SETS[w] / "manifest.json").exists()}}
    lines = []
    if a.out != "results":
        out["posthoc"] = {"note": POSTHOC_NOTE, "fix": a.fix, "code_commit": _commit()}
        lines += [f"> **{POSTHOC_NOTE}**", ">", f"> Fix: {a.fix or '(not given)'}. Code at commit `{_commit()}`.", ""]
    for w, s in out["sets"].items():
        lines += [f"### {w} set: {s['documents']} synthetic reports, {s['results']} results, "
                  f"{s['injected_errors']} injected errors", "",
                  "| System | Precision | Recall | Errors caught | False alarms | Decision errors caught |",
                  "|---|---|---|---|---|---|"]
        for r in s["systems"]:
            lines.append(f"| {r['name']} | {fmt(r['precision'])} | {fmt(r['recall'])} | "
                         f"{r['true_positive']}/{r['true_positive'] + r['false_negative']} | "
                         f"{r['false_positive']} | {r['decision_errors_caught']} |")
        lines.append("")
    if (ROOT / "data" / "replay" / "extract_real.json").exists():
        from eval import score_real
        real = {s: score_real.run(s) for s in ("recount", "rules", "union")}
        pure = real["recount"]["total"]
        out["real_papers"] = {
            "note": "8 real open-access papers (CC BY), hand-made answer key in data/real/key.json; run once.",
            "papers": [{k: r[k] for k in ("id", "doi", "licence", "field")} for r in real["recount"]["rows"]],
            "systems": {s: {"total": v["total"], "rows": v["rows"]} for s, v in real.items()},
            "pure_model": {"claims": pure.get("pure_claims", 0), "real_errors_among_claims": pure.get("pure_right", 0)}}
        t = {s: v["total"] for s, v in real.items()}
        lines += ["### real papers: 8 open-access articles (CC BY), "
                  f"{t['recount']['key']} checkable results, {t['recount']['errors']} real inconsistency", "",
                  "| System | Read and checked | Missed | Real errors flagged | False alarms |", "|---|---|---|---|---|"]
        for s, name in (("recount", NAMES["recount"]), ("rules", NAMES["rules"]), ("union", NAMES["union"])):
            lines.append(f"| {name} | {t[s].get('read', 0)}/{t[s]['key']} | {t[s].get('missed', 0)} | "
                         f"{t[s].get('caught', 0)}/{t[s]['errors']} | {t[s].get('false_alarm', 0)} |")
        lines.append(f"| {NAMES['pure']} | n/a | n/a | {pure.get('pure_right', 0)}/{t['recount']['errors']} | "
                     f"{pure.get('pure_claims', 0) - pure.get('pure_right', 0)} |")
        lines += ["", "Per paper (Recount):", ""] + score_real.table(real["recount"]) + [""]
    (ROOT / f"{a.out}.json").write_text(json.dumps(out, indent=1), encoding="utf8")
    (ROOT / f"{a.out}.md").write_text("\n".join(lines), encoding="utf8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
