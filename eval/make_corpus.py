"""Build the synthetic evaluation corpus.

Everything here is SYNTHETIC: invented mini reports with known, labelled errors.
Run once; the output is committed so the numbers are reproducible.
"""
import json, random, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import fitz
from recount.stats import p_value

OUT = pathlib.Path(__file__).resolve().parents[1] / "data" / "corpus"
OUT.mkdir(parents=True, exist_ok=True)
rng = random.Random(20261124)

TOPICS = [
    ("Sleep and test scores", "students in a first-year statistics course"),
    ("Reminder messages and library visits", "undergraduates at one university"),
    ("Group size and idea quality", "teams in a design workshop"),
    ("Noise and reading speed", "volunteers in a quiet-room study"),
    ("Feedback timing and quiz accuracy", "students in an online course"),
    ("Plant count and mood ratings", "office workers"),
    ("Note-taking mode and recall", "undergraduates"),
    ("Commute length and sleep", "part-time students"),
    ("Poster colour and recall", "visitors at a campus fair"),
    ("Practice schedule and typing speed", "first-year students"),
]


def make_stmt(style, test, rng, wrong):
    """Return (sentence, truth dict). `wrong` injects a p-value that does not match."""
    if test == "t":
        df1, df2 = rng.choice([18, 24, 28, 38, 58, 78]), None
        stat = round(rng.uniform(1.4, 3.6), 2)
    elif test == "F":
        df1, df2 = rng.choice([1, 2, 3]), rng.choice([27, 57, 96, 116])
        stat = round(rng.uniform(1.8, 7.5), 2)
    elif test == "chi2":
        df1, df2 = rng.choice([1, 2, 3, 4]), None
        stat = round(rng.uniform(3.0, 11.0), 2)
    elif test == "z":
        df1 = df2 = None
        stat = round(rng.uniform(1.4, 3.4), 2)
    else:  # r
        df1, df2 = rng.choice([28, 48, 58, 98]), None
        stat = round(rng.uniform(0.2, 0.55), 2)
    p_true = p_value(test, stat, df1, df2)
    p_rep = max(0.001, round(p_true, 3))
    kind = "ok"
    if wrong:
        if rng.random() < 0.5 and p_true < 0.05:
            p_rep = round(rng.uniform(0.052, 0.09), 3)
            kind = "decision_error"
        elif rng.random() < 0.5 and p_true >= 0.05:
            p_rep = round(rng.uniform(0.012, 0.048), 3)
            kind = "decision_error"
        else:
            f = rng.choice([0.4, 0.55, 1.7, 2.3])
            p_rep = round(min(0.95, max(0.002, p_true * f)), 3)
            kind = "inconsistent"
        if abs(p_rep - p_true) < 0.0025:
            p_rep = round(p_true + 0.012, 3)
            kind = "inconsistent"
        if kind == "inconsistent" and ((p_true < .05) != (p_rep < .05)):
            kind = "decision_error"
    ps = f"{p_rep:.3f}".lstrip("0")
    prel = "="
    if kind == "ok" and p_true < 0.0005:
        prel, ps, p_rep = "<", ".001", 0.001      # APA: report very small p as p < .001
    pp = f"p {prel} {ps}"
    ss = f"{stat:.2f}".lstrip("0") if test == "r" else f"{stat:.2f}"
    if test == "t":
        stext = {0: f"t({df1}) = {ss}, {pp}",
                 1: f"t = {ss}, df = {df1}, {pp}",
                 2: f"a t statistic of {ss} on {df1} degrees of freedom ({pp})",
                 3: f"t({df1}) = {ss} ({pp.replace('= .', '= 0.')})"}[style]
    elif test == "F":
        stext = {0: f"F({df1}, {df2}) = {ss}, {pp}",
                 1: f"F = {ss} with {df1} and {df2} degrees of freedom, {pp}",
                 2: f"F({df1},{df2}) = {ss} ({pp})",
                 3: f"an F ratio of {ss} ({df1}, {df2} df; {pp})"}[style]
    elif test == "chi2":
        N = rng.choice([90, 120, 150, 200])
        stext = {0: f"X²({df1}, N = {N}) = {ss}, {pp}",
                 1: f"chi-square = {ss}, df = {df1}, {pp}",
                 2: f"a chi-square of {ss} with {df1} df ({pp})",
                 3: f"X²({df1}) = {ss}, {pp}"}[style]
    elif test == "z":
        stext = {0: f"z = {ss}, {pp}", 1: f"z = {ss} ({pp})",
                 2: f"a z score of {ss} ({pp})", 3: f"Z = {ss}, {pp}"}[style]
    else:
        stext = {0: f"r({df1}) = {ss}, {pp}", 1: f"r = {ss}, df = {df1}, {pp}",
                 2: f"a correlation of r = {ss} (df = {df1}, {pp})",
                 3: f"r({df1}) = {ss} ({pp})"}[style]
    return stext, dict(test=test, stat=stat, df1=df1, df2=df2, p_reported=p_rep,
                       p_true=round(p_true, 4), label=kind, style=style, p_rel=prel)


def table_rows(rng, wrongs):
    rows, truth = [], []
    for i, w in enumerate(wrongs):
        df1 = rng.choice([28, 38, 58])
        stat = round(rng.uniform(1.5, 3.4), 2)
        p_true = p_value("t", stat, df1)
        p_rep = max(0.001, round(p_true, 3))
        kind = "ok"
        if w:
            p_rep = round(min(0.9, p_true * rng.choice([0.45, 2.2])), 3)
            if abs(p_rep - p_true) < 0.003:
                p_rep = round(p_true + 0.015, 3)
            kind = "decision_error" if (p_true < .05) != (p_rep < .05) else "inconsistent"
        label = f"Outcome {chr(65 + i)}"
        rows.append(f"{label:<12}{df1:>6}{stat:>9.2f}{('%.3f' % p_rep).lstrip('0'):>8}")
        truth.append(dict(test="t", stat=stat, df1=df1, df2=None, p_reported=p_rep,
                          p_true=round(p_true, 4), label=kind, style="table", row=label,
                          quote=rows[-1].strip()))
    return rows, truth


def grim_stmt(rng, wrong):
    n = rng.choice([20, 24, 25, 30, 32])
    k = rng.randint(int(2.5 * n), int(4.5 * n))
    mean = round(k / n, 2)
    kind = "ok"
    if wrong:
        for _ in range(300):
            m = round(rng.uniform(2.5, 4.5), 2)
            if not any(round(s / n, 2) == m for s in range(int(m * n) - 2, int(m * n) + 3)):
                mean, kind = m, "grim_error"
                break
    return (f"The mean rating on the 5-point scale was M = {mean:.2f} (n = {n}).",
            dict(test="grim", mean=mean, n=n, label=kind))


OPENING = ["The main comparison was significant", "The second comparison gave",
           "We also found", "A further check showed", "The last model reported",
           "The follow-up test gave", "Another contrast reached", "The control group result was"]


def build_doc(i, title, who, spec):
    paras = [title,
             f"Synthetic example report {i:02d}. Written for testing; not a real study. "
             f"Participants were {who}."]
    truth = []
    for j, (test, style, wrong) in enumerate(spec["stmts"]):
        s, t = make_stmt(style, test, rng, wrong)
        t["quote"] = s
        paras.append(f"{OPENING[j % len(OPENING)]}: {s}.")
        truth.append(t)
    if spec.get("table"):
        rows, tt = table_rows(rng, spec["table"])
        paras.append("Table 2. Secondary outcomes (independent-samples t tests).")
        paras.append(f"{'Outcome':<12}{'df':>6}{'t':>9}{'p':>8}")
        paras.extend(rows)
        truth.extend(tt)
    for w in spec.get("grim", []):
        s, t = grim_stmt(rng, w)
        t["quote"] = s.rstrip(".")
        paras.append(s)
        truth.append(t)
    return paras, truth


SPECS = [
    dict(stmts=[("t", 0, 0), ("F", 0, 1), ("chi2", 0, 0), ("r", 0, 0)], table=[0, 1, 0], grim=[1]),
    dict(stmts=[("t", 1, 1), ("F", 1, 0), ("z", 2, 0), ("t", 2, 0)], table=[0, 0, 0], grim=[0]),
    dict(stmts=[("t", 0, 0), ("t", 3, 1), ("chi2", 1, 1), ("F", 2, 0)], table=[1, 0, 0], grim=[]),
    dict(stmts=[("F", 3, 0), ("chi2", 2, 0), ("t", 1, 0), ("z", 0, 1)], table=[0, 0], grim=[0, 1]),
    dict(stmts=[("r", 1, 1), ("t", 0, 0), ("F", 1, 0), ("t", 2, 1)], table=[0, 1, 0, 0], grim=[0]),
    dict(stmts=[("chi2", 3, 0), ("t", 2, 0), ("r", 2, 0), ("F", 0, 0)], table=[0, 0, 0], grim=[0]),
    dict(stmts=[("t", 1, 0), ("t", 0, 1), ("F", 3, 1), ("z", 1, 0)], table=[1, 0], grim=[1]),
    dict(stmts=[("r", 3, 0), ("F", 2, 0), ("chi2", 0, 1), ("t", 3, 0)], table=[0, 0, 1], grim=[0]),
    dict(stmts=[("t", 0, 0), ("F", 0, 0), ("chi2", 0, 0), ("r", 0, 0), ("z", 0, 0)], table=[0, 0, 0], grim=[0, 0]),
    dict(stmts=[("t", 2, 0), ("F", 1, 1), ("t", 0, 0), ("r", 1, 0)], table=[0, 0], grim=[1]),
]


def write_pdf(path, paras, mono_prefixes=("Outcome",)):
    doc = fitz.open()
    page = doc.new_page()
    y = 60
    for k, para in enumerate(paras):
        mono = para.startswith(tuple(mono_prefixes))
        lines = 1 if mono else max(1, len(para) // 75 + 1)
        h = (lines + (0.3 if mono else 0.9)) * 14
        if y + h > 780:
            page = doc.new_page()
            y = 60
        if mono:
            page.insert_text((72, y + 10), para, fontname="cour", fontsize=10)
        else:
            page.insert_textbox(fitz.Rect(72, y, 523, y + h), para,
                                fontname="hebo" if k == 0 else "helv",
                                fontsize=14 if k == 0 else 11)
        y += h
    doc.save(path)


def main():
    manifest = []
    for i, (spec, (title, who)) in enumerate(zip(SPECS, TOPICS), 1):
        paras, truth = build_doc(i, title, who, spec)
        name = f"d{i:02d}"
        write_pdf(OUT / f"{name}.pdf", paras)
        (OUT / f"{name}.truth.json").write_text(json.dumps(truth, indent=1, ensure_ascii=False), encoding="utf8")
        manifest.append(dict(id=name, title=title, results=len(truth),
                             errors=sum(t["label"] != "ok" for t in truth)))
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=1), encoding="utf8")
    print(json.dumps(manifest))


if __name__ == "__main__":
    main()
