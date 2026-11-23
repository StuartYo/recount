"""Build the SECOND holdout set (data/holdout2). SYNTHETIC reports, written after the
real-paper test, with a separate script and separate sentence templates.

How it differs from make_corpus.py / make_holdout.py (nothing is imported from them):
  * two-column pages, like a journal, so text from the two columns can interleave
  * wording copied from patterns seen in published papers: brackets t[40], Welch df t(88.9),
    "p = 0.000", "p < .01", effect sizes after p, F (1,120) with odd spacing, chi-square with N,
    regression lines with b and SE, results inside a table cell, unicode minus signs
  * labels are computed here with scipy using the exact (decimal) degrees of freedom
  * new seed, new topics, own PDF writer
The Recount code was committed before this set was first run, and the set was run once.

  python eval/make_holdout2.py
"""
import json, math, pathlib, random
import pymupdf as fitz  # PyMuPDF
from scipy import stats as sp

OUT = pathlib.Path(__file__).resolve().parents[1] / "data" / "holdout2"
rng = random.Random(20261124)
# Noto Serif (SIL Open Font License), embedded as a subset, so chi, eta and the minus sign print correctly
FONT = "C:/Windows/Fonts/NotoSerifTC-VF.ttf"


def p_of(test, x, d1=None, d2=None):
    x = abs(x)
    return {"t": lambda: 2 * sp.t.sf(x, d1), "F": lambda: sp.f.sf(x, d1, d2), "chi2": lambda: sp.chi2.sf(x, d1),
            "z": lambda: 2 * sp.norm.sf(x), "r": lambda: 2 * sp.t.sf(abs(x) * math.sqrt(d1 / (1 - x * x)), d1)}[test]()


def fmt_p(p, style):
    """Print a p-value the way papers do. Returns (relation, text)."""
    if style == "lead0":
        return ("<", "0.001") if p < 0.001 else ("=", f"{p:.3f}")
    if style == "zero":
        return ("=", "0.000") if p < 0.0005 else ("=", f"{p:.3f}")
    if style == "two":
        return ("<", ".01") if p < 0.01 else ("=", f"{p:.2f}".lstrip("0"))
    return ("<", ".001") if p < 0.001 else ("=", f"{p:.3f}".lstrip("0"))


def draw(test, sig):
    """Pick degrees of freedom and a statistic; sig steers it to either side of .05."""
    if test == "t":
        d1 = rng.choice([18, 24, 40, 57, 82, 119]) if rng.random() < .7 else round(rng.uniform(30, 99), 1)
        x = rng.uniform(2.2, 4.5) if sig else rng.uniform(0.1, 1.7)
        return d1, None, x
    if test == "F":
        d1, d2 = rng.choice([(1, 40), (1, 81), (2, 117), (1, 158), (4, 79), (3, 96)])
        x = rng.uniform(5, 14) if sig else rng.uniform(0.1, 2.2)
        return d1, d2, x
    if test == "chi2":
        d1 = rng.choice([1, 2, 3, 4])
        x = rng.uniform(6 + 2 * d1, 14 + 2 * d1) if sig else rng.uniform(0.2, 1.5 + d1)
        return d1, None, x
    if test == "r":
        d1 = rng.choice([38, 58, 98])
        x = rng.uniform(0.33, 0.55) if sig else rng.uniform(0.02, 0.15)
        return d1, None, x
    return None, None, (rng.uniform(2.1, 3.8) if sig else rng.uniform(0.1, 1.6))


def statement(test, error, n_people):
    """One reported result. error: None, 'p' (wrong p, same side) or 'flip' (wrong side of .05)."""
    sig = rng.random() < .6
    d1, d2, x = draw(test, sig)
    sdec = 3 if rng.random() < .25 else (1 if test in ("t", "F") and rng.random() < .15 else 2)
    stat_text = f"{x:.{sdec}f}"
    x_print = float(stat_text)
    p_true = p_of(test, x_print, d1, d2)
    pstyle = rng.choice(["lead0", "apa", "apa", "zero", "two"])
    if error == "flip":
        p_rep = rng.uniform(0.06, 0.2) if p_true < .05 else rng.uniform(0.005, 0.04)
        pstyle = "lead0" if pstyle in ("zero", "two") else pstyle
    elif error == "p":
        p_rep = min(.95, p_true * rng.choice([2.6, 3.5])) if p_true > 0.07 else None
        if p_rep is None or p_true < 0.002:
            return statement(test, "flip", n_people)
        pstyle = "lead0" if pstyle in ("zero", "two") else pstyle
    else:
        p_rep = p_true
    rel, ptext = fmt_p(p_rep, pstyle)
    neg = test in ("t", "z") and rng.random() < .3
    shown = ("−" if neg else "") + stat_text
    if test == "r":
        shown = stat_text.lstrip("0") if rng.random() < .5 else stat_text
    br = rng.random() < .3
    o, c = ("[", "]") if br else ("(", ")")
    sp_ = " " if rng.random() < .4 else ""
    if test == "t":
        core = f"t{sp_}{o}{d1}{c} = {shown}"
    elif test == "F":
        core = f"F{sp_}{o}{d1},{' ' if rng.random() < .6 else ''}{d2}{c} = {shown}"
    elif test == "chi2":
        core = f"χ2{o}{d1}, N = {n_people}{c} = {shown}" if rng.random() < .4 else f"χ2{sp_}{o}{d1}{c} = {shown}"
    elif test == "r":
        core = f"r{o}{d1}{c} = {shown}"
    else:
        core = f"z = {shown}"
    tail = rng.choice(["", f", ηp2 = {rng.uniform(.02, .4):.2f}", f", d = {rng.uniform(.1, .9):.2f}", ""])
    text = f"{core}, p {rel} {ptext}{tail if test != 'chi2' else ''}"
    # label from the printed numbers, allowing for rounding of both
    h = 0.5 * 10 ** -sdec
    ps = [p_of(test, x_print + e, d1, d2) for e in (-h, 0, h)]
    lo, hi = min(ps), max(ps)
    pr = float(ptext)
    if rel == "<":
        ok = lo < pr
    else:
        u = 0.5 * 10 ** -(len(ptext.split(".")[1]))
        ok = pr - u <= hi and pr + u >= lo
    label = "ok" if ok else ("decision_error" if (pr <= .05 if rel == "=" else True) != (p_true < .05) else "inconsistent")
    if error and ok:   # the planted change happened to stay inside rounding: try again
        return statement(test, error, n_people)
    if not error and not ok:
        return statement(test, None, n_people)
    return text, dict(test=test, stat=-x_print if neg else x_print, stat_text=shown.replace("−", "-"), df1=d1, df2=d2,
                      p_reported=pr, p_rel=rel, p_text=ptext, p_true=round(p_true, 5), label=label, quote=text)


FRAMES = [
    "Participants in the {g1} condition reported higher scores than those in the {g2} condition, {s}.",
    "The main effect of {f} was significant, {s}, whereas the interaction was not, {s2}.",
    "We found no reliable difference in {m} between groups ({s}).",
    "A {f} × time mixed ANOVA revealed a main effect of time, {s}.",
    "This difference was statistically significant, {s}.",
    "The total effect was significant, b = {b}, SE = {se}, {s}, while the direct effect was not, b = {b2}, SE = {se2}, {s2}.",
    "A likelihood-ratio test comparing the two models gave {s}.",
    "Scores on the {m} scale correlated with {m2}, {s}.",
    "Simple-effects analyses showed a group difference in the high-load condition ({s}) but not in the low-load condition ({s2}).",
    "As predicted, {m} improved after training [{s}].",
]

TOPICS = [("Standing desks and afternoon recall", ["standing", "sitting"], "desk type", "recall", "attention"),
          ("Plant cover in classrooms and stress ratings", ["plant", "bare-room"], "room", "stress", "sleep"),
          ("Typing versus handwriting and quiz scores", ["handwriting", "typing"], "note mode", "quiz", "effort"),
          ("Morning light exposure and reaction time", ["bright-light", "dim-light"], "light", "reaction time", "mood"),
          ("Short walks between lectures and focus", ["walk", "rest"], "break type", "focus", "fatigue"),
          ("Font size on slides and comprehension", ["large-font", "small-font"], "font", "comprehension", "reading speed"),
          ("Group size in tutorials and participation", ["small-group", "large-group"], "group size", "participation", "confidence"),
          ("Background noise and proofreading accuracy", ["quiet", "cafe-noise"], "noise", "accuracy", "workload")]

PLAN = [  # per document: tests in prose, errors to plant (index into list), table rows
    dict(tests=["t", "F", "F", "chi2", "r", "t", "z"], errors={1: "flip", 5: "p"}, table=3, table_err=None),
    dict(tests=["F", "t", "t", "chi2", "F"], errors={3: "p"}, table=4, table_err=2),
    dict(tests=["t", "t", "F", "r", "chi2", "t", "F"], errors={0: "p", 6: "flip"}, table=0, table_err=None),
    dict(tests=["chi2", "F", "F", "t", "z"], errors={}, table=3, table_err=0),
    dict(tests=["t", "F", "r", "t", "F", "chi2"], errors={2: "flip"}, table=2, table_err=None),
    dict(tests=["F", "F", "t", "t", "chi2", "z", "t"], errors={4: "p", 1: "p"}, table=0, table_err=None),
    dict(tests=["t", "chi2", "F", "r"], errors={}, table=4, table_err=3),
    dict(tests=["F", "t", "t", "F", "t"], errors={0: "flip", 3: "p"}, table=2, table_err=None),
]


def build(i, topic, plan):
    title, (g1, g2), f, m, m2 = topic
    n_people = rng.choice([84, 96, 120, 160])
    sents, truth = [], []
    stmts = [statement(t, plan["errors"].get(k), n_people) for k, t in enumerate(plan["tests"])]
    k = 0
    while k < len(stmts):
        fr = rng.choice(FRAMES)
        two = "{s2}" in fr and k + 1 < len(stmts)
        if "{s2}" in fr and not two:
            fr = FRAMES[4]
        s = stmts[k][0]
        s2 = stmts[k + 1][0] if two else ""
        sents.append(fr.format(g1=g1, g2=g2, f=f, m=m, m2=m2, s=s, s2=s2, b=f"{rng.uniform(.2, 8):.2f}",
                               se=f"{rng.uniform(.1, 3):.2f}", b2=f"{rng.uniform(.1, 2):.2f}", se2=f"{rng.uniform(.1, 3):.2f}"))
        truth.append(stmts[k][1])
        if two:
            truth.append(stmts[k + 1][1])
        k += 2 if two else 1
    rows = []
    for j in range(plan["table"]):
        test = "t"
        text, tr = statement(test, "p" if plan["table_err"] == j else None, n_people)
        label = ["Attention", "Recall", "Mood", "Effort", "Sleep"][j]
        rows.append((label, f"{rng.uniform(2, 5):.2f} ({rng.uniform(.5, 1.4):.2f})",
                     f"{rng.uniform(2, 5):.2f} ({rng.uniform(.5, 1.4):.2f})", text.split(", η")[0].split(", d =")[0]))
        tr["quote"] = rows[-1][3]
        tr["style"] = "table_cell"
        truth.append(tr)
    intro = (f"{title}. This report is synthetic: it was written to test software and describes no real study. "
             f"We recruited {n_people} volunteers and assigned them to the {g1} or the {g2} condition. "
             f"Outcomes were {m} and {m2}, each measured twice. All tests are two-sided.")
    return title, intro, sents, rows, truth


def write_pdf(path, doc_id, title, intro, sents, rows):
    pdf = fitz.open()
    page = pdf.new_page(width=595, height=842)
    page.insert_font(fontname="ns", fontfile=FONT)
    page.insert_textbox(fitz.Rect(50, 40, 545, 70), title, fontsize=15, fontname="ns")
    page.insert_textbox(fitz.Rect(50, 72, 545, 90), f"Synthetic test report {doc_id.upper()} (not a real study)",
                        fontsize=8.5, fontname="ns")
    body = intro + "\n\nResults\n" + " ".join(sents[: len(sents) // 2 + 1])
    body2 = " ".join(sents[len(sents) // 2 + 1:]) + "\n\nNo other analyses were run."
    assert page.insert_textbox(fitz.Rect(50, 100, 290, 800), body, fontsize=9.5, fontname="ns", lineheight=1.25) >= 0
    y = 100
    if rows:
        page.insert_textbox(fitz.Rect(305, y, 545, y + 26), "Table 1. Group means (SD) and comparisons.",
                            fontsize=8.5, fontname="ns")
        y += 24
        for c, (x0, x1) in zip(["Measure", "Group A", "Group B", "Test"], [(305, 360), (360, 410), (410, 460), (460, 545)]):
            page.insert_textbox(fitz.Rect(x0, y, x1, y + 12), c, fontsize=8, fontname="ns")
        y += 14
        for r in rows:
            for c, (x0, x1) in zip(r, [(305, 360), (360, 410), (410, 460), (460, 545)]):
                page.insert_textbox(fitz.Rect(x0, y, x1, y + 24), c, fontsize=7.5, fontname="ns", lineheight=1.15)
            y += 24
        y += 10
    assert page.insert_textbox(fitz.Rect(305, y, 545, 800), body2, fontsize=9.5, fontname="ns", lineheight=1.25) >= 0
    pdf.subset_fonts()
    pdf.save(str(path), garbage=4, deflate=True)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    man = []
    for i, (topic, plan) in enumerate(zip(TOPICS, PLAN), 1):
        d = f"k{i:02d}"
        title, intro, sents, rows, truth = build(i, topic, plan)
        write_pdf(OUT / f"{d}.pdf", d, title, intro, sents, rows)
        (OUT / f"{d}.truth.json").write_text(json.dumps(truth, indent=1, ensure_ascii=False), encoding="utf8")
        man.append({"id": d, "title": title, "results": len(truth), "errors": sum(t["label"] != "ok" for t in truth)})
    (OUT / "manifest.json").write_text(json.dumps(man, indent=1), encoding="utf8")
    print(sum(m["results"] for m in man), "results,", sum(m["errors"] for m in man), "errors")


if __name__ == "__main__":
    main()
