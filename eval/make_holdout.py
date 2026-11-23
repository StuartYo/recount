"""Build the HOLDOUT corpus (SYNTHETIC, written on a different day from the dev set).

Differences from the dev corpus, so the extractor is not tuned to it:
  * new random seed and new topics
  * two results inside one long sentence, results at line breaks
  * a table with M, SD, n, t, p columns (means are also GRIM-checked)
The threshold and code were frozen before this set was first run.
"""
import json, random, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from eval.make_corpus import make_stmt, grim_stmt, write_pdf
from recount.stats import p_value

OUT = pathlib.Path(__file__).resolve().parents[1] / "data" / "holdout"
OUT.mkdir(parents=True, exist_ok=True)
rng = random.Random(9032)   # new seed after h01/h04 of seed 4471 were seen while debugging

TOPICS = [
    ("Background music and essay length", "second-year students"),
    ("Lab reminder e-mails and attendance", "students in two lab sections"),
    ("Desk lamp colour and alertness", "evening-class students"),
    ("Peer review rounds and grades", "a writing course"),
    ("Step goals and sleep quality", "dormitory residents"),
    ("Flash-card spacing and vocabulary", "language learners"),
    ("Seat position and participation", "lecture attendees"),
    ("Break length and puzzle errors", "volunteers"),
]

JOIN = ["Compared with the control group, the treatment group scored higher, {a}, and the effect held after removing outliers, {b}.",
        "The interaction was reliable ({a}); a simple-effects test at the high level gave {b}.",
        "Two analyses were run. In the first, {a}. In the second, which added age as a covariate, {b}."]


def table(rng, wrongs):
    head = f"{'Measure':<10}{'M':>7}{'SD':>7}{'n':>5}{'t':>8}{'p':>8}"
    rows, truth = [head], []
    for i, w in enumerate(wrongs):
        n = rng.choice([20, 25, 30])
        k = rng.randint(int(2.2 * n), int(4.6 * n))
        mean = round(k / n, 2)
        g_label = "ok"
        if w == "grim":
            for _ in range(300):
                m = round(rng.uniform(2.3, 4.5), 2)
                if not any(round(s / n, 2) == m for s in range(int(m * n) - 2, int(m * n) + 3)):
                    mean, g_label = m, "grim_error"
                    break
        sd = round(rng.uniform(0.6, 1.3), 2)
        df1 = 2 * n - 2
        stat = round(rng.uniform(1.3, 3.5), 2)
        p_true = p_value("t", stat, df1)
        p_rep = max(0.001, round(p_true, 3))
        t_label = "ok"
        if w == "p":
            p_rep = round(min(0.9, p_true * rng.choice([0.4, 2.4])), 3)
            if abs(p_rep - p_true) < 0.003:
                p_rep = round(p_true + 0.015, 3)
            t_label = "decision_error" if (p_true < .05) != (p_rep < .05) else "inconsistent"
        name = ["Recall", "Speed", "Accuracy", "Effort", "Mood"][i]
        row = f"{name:<10}{mean:>7.2f}{sd:>7.2f}{n:>5}{stat:>8.2f}{('%.3f' % p_rep).lstrip('0'):>8}"
        rows.append(row)
        truth.append(dict(test="t", stat=stat, df1=df1, df2=None, p_reported=p_rep, p_true=round(p_true, 4),
                          label=t_label, style="table_mt", row=name, quote=row.strip(),
                          note=f"df = 2n - 2 = {df1}, stated in the table caption"))
        truth.append(dict(test="grim", mean=mean, n=n, label=g_label, style="table_mt", quote=row.strip()))
    return rows, truth


SPECS = [
    dict(pairs=[(("t", 1, 0), ("F", 0, 1))], single=[("chi2", 2, 0), ("z", 3, 0)], table=["", "p", ""], grim=[0]),
    dict(pairs=[(("F", 2, 0), ("t", 0, 1))], single=[("r", 2, 0)], table=["grim", "", ""], grim=[]),
    dict(pairs=[(("t", 3, 0), ("t", 1, 0))], single=[("chi2", 1, 1), ("F", 3, 0)], table=["", ""], grim=[1]),
    dict(pairs=[(("z", 1, 1), ("r", 0, 0))], single=[("t", 2, 0)], table=["p", "", "grim"], grim=[0]),
    dict(pairs=[(("F", 1, 0), ("F", 0, 0))], single=[("t", 0, 0), ("r", 3, 0)], table=["", "", ""], grim=[0]),
    dict(pairs=[(("t", 0, 1), ("chi2", 3, 0))], single=[("z", 2, 0)], table=["", "p"], grim=[1]),
    dict(pairs=[(("r", 1, 0), ("t", 2, 1))], single=[("F", 2, 0)], table=["grim", ""], grim=[0]),
    dict(pairs=[(("t", 1, 0), ("z", 0, 0))], single=[("chi2", 0, 0), ("F", 1, 0)], table=["", "", ""], grim=[0]),
]


def build(i, title, who, spec):
    paras = [title, f"Synthetic holdout report H{i:02d}. Written for testing; not a real study. "
                    f"Participants were {who}."]
    truth = []
    for j, (a, b) in enumerate(spec["pairs"]):
        sa, ta = make_stmt(a[1], a[0], rng, a[2])
        sb, tb = make_stmt(b[1], b[0], rng, b[2])
        ta["quote"], tb["quote"] = sa, sb
        paras.append(JOIN[(i + j) % len(JOIN)].format(a=sa, b=sb))
        truth += [ta, tb]
    for test, style, wrong in spec["single"]:
        s, t = make_stmt(style, test, rng, wrong)
        t["quote"] = s
        paras.append(f"As a robustness check we report {s}, which matches the main analysis.")
        truth.append(t)
    if spec["table"]:
        rows, tt = table(rng, spec["table"])
        paras.append("Table 3. Group means with independent-samples t tests (equal groups of n; df = 2n - 2).")
        paras.extend(rows)
        truth += tt
    for w in spec["grim"]:
        s, t = grim_stmt(rng, w)
        t["quote"] = s.rstrip(".")
        paras.append(s)
        truth.append(t)
    return paras, truth


def main():
    manifest = []
    for i, (spec, (title, who)) in enumerate(zip(SPECS, TOPICS), 1):
        paras, truth = build(i, title, who, spec)
        name = f"h{i:02d}"
        write_pdf(OUT / f"{name}.pdf", paras,
                  mono_prefixes=("Measure", "Recall", "Speed", "Accuracy", "Effort", "Mood"))
        (OUT / f"{name}.truth.json").write_text(json.dumps(truth, indent=1, ensure_ascii=False), encoding="utf8")
        manifest.append(dict(id=name, title=title, results=len(truth),
                             errors=sum(t["label"] != "ok" for t in truth)))
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=1), encoding="utf8")
    print(json.dumps(manifest))


if __name__ == "__main__":
    main()
