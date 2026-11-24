"""Score Recount on the 8 real open-access papers (data/real) against the hand-made key.

The key's labels are computed here with scipy, separately from Recount's checker: exact
(decimal) degrees of freedom, two-sided p, and the rounding of both printed numbers.

Counts per paper:
  key results     results with statistic, df and p printed together (data/real/key.json)
  read            key results Recount copied correctly and checked
  missed          key results Recount did not copy (or copied with wrong numbers)
  real errors     key results whose printed p does not fit the statistic (by the key)
  caught          real errors Recount flagged
  false alarms    results Recount flagged that the key says are fine, or that are not results
                  (every GRIM flag counts here: none of these papers reports a mean of whole-number ratings)
  extra           items Recount read that are not in the key (and how they were judged)

  python eval/score_real.py       (prints the per-paper table and every flag and miss)
"""
import json, math, pathlib, sys
from collections import Counter
from scipy import stats as sp
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from recount import analyze as an, extract as ex
from recount.pdf import read_pages

REAL = ROOT / "data" / "real"
REPLAY = ROOT / "data" / "replay"


def _dec(s):
    s = str(s).strip().lstrip("-−").lower().split("e")[0]
    return len(s.split(".")[1]) if "." in s else 0


def _half_unit(s):
    """Half of the last printed digit: 0.005 for "0.21", 0.0005e-112 for "9.977e-112"."""
    s = str(s).strip().lower()
    exp = int(s.split("e")[1]) if "e" in s else 0
    return 0.5 * 10 ** (-_dec(s) + exp)


def _p(test, x, d1, d2, tail="two"):
    x = abs(x)
    if test == "r":   # r with df = N - 2, tested as t
        test, x = "t", x * math.sqrt(d1 / max(1e-12, 1 - x * x))
    if test == "t":
        p = 2 * sp.t.sf(x, d1)
    elif test == "F":
        p = sp.f.sf(x, d1, d2)
    elif test == "chi2":
        p = sp.chi2.sf(x, d1)
    elif test == "z":
        p = 2 * sp.norm.sf(x)
    else:
        raise ValueError(test)
    return p / 2 if tail == "one" and test in ("t", "z") else p


def _fits(k, ps):
    lo, hi = min(ps), max(ps)
    pr = float(k["p"])
    if k["p_rel"] == "<":
        return lo < pr
    u = _half_unit(k["p"])
    return pr - u <= hi and pr + u >= lo


def label(k):
    """ok / inconsistent / decision_error for one key entry, by hand rule with scipy.
    Honours a key entry's `tail` ("one" only where the paper says the test is one-sided; the
    printed p may be for either direction, so p and 1 - p are both accepted) and p printed in
    scientific notation (the rounding unit is the mantissa's last digit)."""
    x = float(k["stat"].replace("−", "-"))
    d1 = float(k["df1"]) if k["df1"] else None
    d2 = float(k["df2"]) if k["df2"] else None
    tail = k.get("tail", "two")
    h = _half_unit(k["stat"])
    ps = [_p(k["test"], abs(x) + e, d1, d2, tail) for e in (-h, 0, h)]
    cands = [ps]
    if tail == "one" and k["test"] in ("t", "z", "r"):
        cands.append([1 - p for p in ps])
    pr = float(k["p"])
    sig_rep = pr <= 0.05
    for c in cands:
        if _fits(k, c):
            return "ok", c[1]
    pc = min((c[1] for c in cands), key=lambda v: abs(v - pr))
    return ("decision_error" if sig_rep != (pc < 0.05) else "inconsistent"), pc


def _num(x):
    try:
        return round(abs(float(str(x).replace("−", "-").strip().lstrip("=<> "))), 3)
    except (TypeError, ValueError):
        return None


def kkey(k):
    return (_num(k["stat"]), _num(k["p"]))


def rkey(r):
    if r.get("kind") == "mean":   # the key has no means: none of these papers reports whole-number ratings
        return ("mean", _num(r.get("mean")), r.get("n"))
    return (_num(r.get("stat")), _num(r.get("p_reported")))


def run(system="recount", which="real"):
    """system: recount (saved model output), rules (APA-only regex, statcheck-like) or union
    (rules first, the model's saved output only for what the rules left).
    which: real (data/real, r01-r08) or real2 (data/real2, the second set, key frozen first)."""
    folder = ROOT / "data" / which
    man = json.loads((folder / "manifest.json").read_text(encoding="utf8"))
    key = json.loads((folder / "key.json").read_text(encoding="utf8"))
    rp = json.loads((REPLAY / f"extract_{which}.json").read_text(encoding="utf8"))
    pf = REPLAY / f"pure_{which}.json"
    pure = json.loads(pf.read_text(encoding="utf8")) if pf.exists() else {"docs": {}}
    rows, details, tot = [], [], Counter()
    for m in man:
        d = m["id"]
        ks = [k for k in key["results"] if k["doc"] == d]
        for k in ks:
            k["label"], k["p_computed"] = label(k)
        pages = read_pages(str(folder / f"{d}.pdf"))
        if system == "recount":
            raw = rp["docs"].get(d, [])
        elif system == "union":
            raw = ex.extract_union(pages, replay=rp["docs"].get(d, []))
        else:
            raw = ex.extract_rules(pages)
        res = an.analyze(raw, pages)
        checked = [r for r in res if r["status"] not in ("unreadable", "unverified_quote")]
        pool = Counter(rkey(r) for r in checked)
        flagged = Counter(rkey(r) for r in checked if r["status"] in an.FLAGS)
        c = Counter(key=len(ks), errors=sum(k["label"] != "ok" for k in ks))
        used = Counter()
        for k in ks:
            kk = kkey(k)
            if used[kk] < pool[kk]:
                used[kk] += 1
                c["read"] += 1
                hit = used[kk] <= flagged[kk]
                if k["label"] != "ok":
                    c["caught"] += hit
                    if not hit:
                        details.append(f"{d} not flagged (real error): {k['quote']} [{k['label']}, p = {k['p_computed']:.4f}]")
                elif hit:
                    c["false_alarm"] += 1
                    r = next(r for r in checked if rkey(r) == kk and r["status"] in an.FLAGS)
                    details.append(f"{d} FALSE ALARM: {k['quote']} -> read as {r['test']}({r.get('df1')}"
                                   f"{', ' + str(r['df2']) if r.get('df2') is not None else ''}) = {r['stat_text']}, "
                                   f"p {r['p_relation']} {r['p_text']}; {r['status']}")
            else:
                c["missed"] += 1
                if k["label"] != "ok":
                    details.append(f"{d} MISSED a real error: {k['quote']}")
                else:
                    details.append(f"{d} missed: {k['quote']}")
        keyset = Counter(kkey(k) for k in ks)
        for r in checked:
            kk = rkey(r)
            if keyset[kk] > 0:
                keyset[kk] -= 1
                continue
            c["extra"] += 1
            c["extra_" + r["status"]] += 1
            if r["status"] in an.FLAGS:
                c["false_alarm"] += 1
            what = (f"mean {r['mean_text']}, n {r['n']}" if r.get("kind") == "mean" else
                    f"{r['test']} {r['stat_text']}, df {r.get('df1')}/{r.get('df2')}, p {r['p_relation']} {r['p_text']}")
            details.append(f"{d} extra ({r['status']}): {r['quote'][:110]!r} read as {what}")
        c["dropped"] = sum(r["status"] in ("unreadable", "unverified_quote") for r in res)
        c["pure_claims"] = len(pure["docs"].get(d, {}).get("errors", []))
        c["pure_right"] = sum(1 for e in pure["docs"].get(d, {}).get("errors", [])
                              if any(kkey(k) == (_num(e.get("stat")), _num(e.get("p"))) and k["label"] != "ok" for k in ks))
        tot.update(c)
        rows.append({"id": d, "doi": m["doi"], "licence": m["licence"], "field": m["field"], **dict(c)})
    return {"papers": len(man), "meta": rp["meta"], "rows": rows, "total": dict(tot), "details": details,
            "key": [dict(k) for k in key["results"]], "not_checkable": key["not_checkable_as_printed"]}


COLS = [("key", "Results in key"), ("read", "Read and checked"), ("missed", "Missed"), ("errors", "Real errors"),
        ("caught", "Errors flagged"), ("false_alarm", "False alarms"), ("extra", "Other items read")]


def table(out):
    lines = ["| Paper | DOI | Licence | " + " | ".join(c[1] for c in COLS) + " |",
             "|---|---|---|" + "---|" * len(COLS)]
    for r in out["rows"]:
        lines.append(f"| {r['id']} | {r['doi']} | {r['licence']} | " + " | ".join(str(r.get(c[0], 0)) for c in COLS) + " |")
    t = out["total"]
    lines.append("| **Total** | | | " + " | ".join(f"**{t.get(c[0], 0)}**" for c in COLS) + " |")
    return lines


SYSTEMS = (("recount", "Recount: model copies numbers, code recomputes"),
           ("rules", "APA-only regex + same checker (statcheck-like)"),
           ("union", "Union: regex first, model reads only what the regex missed"))


def report(which, out_name, posthoc=""):
    """Score the three systems on one set of real papers and write <out_name>.json / .md.
    For real2 this is the one scored run: the file is written once and never overwritten."""
    jf, mf = ROOT / f"{out_name}.json", ROOT / f"{out_name}.md"
    if jf.exists() or mf.exists():
        raise SystemExit(f"{jf.name} already exists: the scored run of {which} is not repeated.")
    import subprocess
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True,
                            text=True).stdout.strip() or "unknown"
    res = {s: run(s, which) for s, _ in SYSTEMS}
    t = {s: v["total"] for s, v in res.items()}
    pure = t["recount"]
    data = {"set": which, "code_commit": commit, "model": res["recount"]["meta"],
            "note": ("POST-HOC, AFTER THE ONE SCORED RUN: " + posthoc + " Same saved model output, scored again; "
                     "the scored run stays in results_real2.json.") if posthoc else
                    ("One scored run. The answer key was committed (git tag real2-freeze) before any system "
                     "was run on these papers; the code was committed before this run and not changed for it."),
            "systems": {s: {"total": v["total"], "rows": v["rows"], "details": v["details"]} for s, v in res.items()},
            "pure_model": {"claims": pure.get("pure_claims", 0), "real_errors_among_claims": pure.get("pure_right", 0)},
            "key_labels": [{k: e[k] for k in ("doc", "test", "stat", "df1", "df2", "p_rel", "p", "label")}
                           for e in res["recount"]["key"]]}
    lines = [f"### {which}: {len(res['recount']['rows'])} open-access papers (CC BY), "
             f"{t['recount']['key']} checkable results, {t['recount']['errors']} real inconsistencies", "",
             f"> {data['note']} Code at commit `{commit}`.", "",
             "| System | Read and checked | Missed | Real errors flagged | False alarms |", "|---|---|---|---|---|"]
    for s, name in SYSTEMS:
        lines.append(f"| {name} | {t[s].get('read', 0)}/{t[s]['key']} | {t[s].get('missed', 0)} | "
                     f"{t[s].get('caught', 0)}/{t[s]['errors']} | {t[s].get('false_alarm', 0)} |")
    lines.append(f"| Same model asked to find the errors itself | n/a | n/a | "
                 f"{pure.get('pure_right', 0)}/{t['recount']['errors']} | "
                 f"{pure.get('pure_claims', 0) - pure.get('pure_right', 0)} |")
    for s, name in SYSTEMS:
        lines += ["", f"Per paper ({name}):", ""] + table(res[s])
    jf.write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf8")
    mf.write_text("\n".join(lines) + "\n", encoding="utf8")
    print("\n".join(lines))


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--which", default="real")
    ap.add_argument("--out", default="", help="write <out>.json/.md once (used for the real2 scored run)")
    ap.add_argument("--posthoc", default="", help="what was changed after the scored run (marks the file post-hoc)")
    a = ap.parse_args()
    if a.out:
        report(a.which, a.out, a.posthoc)
    else:
        for name, _ in SYSTEMS:
            out = run(name, a.which)
            print(f"## {name}")
            print("\n".join(table(out)))
            print()
            print("\n".join(out["details"]))
            print(out["total"])
