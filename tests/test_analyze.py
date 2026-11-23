import json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from recount import analyze as an


PAGES = ["Intro text.", "The effect was t(24) = 2.89, p = .030 in the main sample.\nM = 3.47 (n = 25)"]


def raw(**kw):
    base = {"kind": "test", "test": "t", "stat": "2.89", "df1": "24", "df2": None,
            "p": "= .030", "quote": "t(24) = 2.89, p = .030"}
    base.update(kw)
    return base


def test_page_is_found():
    res = an.analyze([raw()], PAGES)
    assert res[0]["page"] == 2
    assert res[0]["status"] == "inconsistent"


def test_invented_quote_is_not_trusted():
    res = an.analyze([raw(quote="t(24) = 9.99, p = .030")], PAGES)
    assert res[0]["status"] == "unverified_quote"
    assert an.summary(res)["flagged"] == 0


def test_grim_flag():
    res = an.analyze([{"kind": "mean", "mean": "3.47", "n": "25", "quote": "M = 3.47 (n = 25)"}], PAGES)
    assert res[0]["status"] == "grim_error"


def test_unreadable_item():
    res = an.analyze([{"kind": "test", "test": "t", "stat": "x"}], PAGES)
    assert res[0]["status"] == "unreadable"


def test_mean_with_zero_n_is_unreadable_not_a_crash():
    """Real paper r02: the model copied a mean with n = 0. That must not stop the whole report."""
    res = an.analyze([{"kind": "mean", "mean": "3.10", "n": "0", "quote": "x"}], PAGES)
    assert res[0]["status"] == "unreadable"


def test_results_json_matches_results_md():
    """Every number shown in results.md must come from results.json."""
    data = json.loads((ROOT / "results.json").read_text(encoding="utf8"))
    md = (ROOT / "results.md").read_text(encoding="utf8")
    f = lambda x: "n/a" if x is None else f"{x:.2f}"
    for st in data["sets"].values():
        for s in st["systems"]:
            row = (f"| {s['name']} | {f(s['precision'])} | {f(s['recall'])} | "
                   f"{s['true_positive']}/{s['true_positive'] + s['false_negative']} | {s['false_positive']} |")
            assert row in md, row
