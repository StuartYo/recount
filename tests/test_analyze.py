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


import pytest


@pytest.mark.parametrize("name", ["results", "results_posthoc_1_minus", "results_posthoc_2_minus_and_tables"])
def test_results_json_matches_results_md(name):
    """Every number shown in a results .md file must come from its .json file."""
    data = json.loads((ROOT / f"{name}.json").read_text(encoding="utf8"))
    md = (ROOT / f"{name}.md").read_text(encoding="utf8")
    if name != "results":
        assert "POST-HOC FIX, AFTER THE HOLDOUT WAS SCORED" in md and data["posthoc"]["code_commit"]
    f = lambda x: "n/a" if x is None else f"{x:.2f}"
    for st in data["sets"].values():
        for s in st["systems"]:
            row = (f"| {s['name']} | {f(s['precision'])} | {f(s['recall'])} | "
                   f"{s['true_positive']}/{s['true_positive'] + s['false_negative']} | {s['false_positive']} |")
            assert row in md, row


# ---- Unicode minus sign (second holdout set: 3 of the 4 missed errors) ----------------

MINUS_PAGES = ["Groups did not differ, t(82) = \u22120.62, p = .950, d = 0.14."]


def test_unicode_minus_in_copied_statistic_is_read():
    """The model copies the sign as printed (U+2212). It must still be checked."""
    res = an.analyze([raw(stat="\u22120.62", df1="82", p="= .950",
                          quote=MINUS_PAGES[0])], MINUS_PAGES)
    assert res[0]["status"] == "inconsistent"
    assert res[0]["stat"] == -0.62


def test_ascii_minus_copied_from_unicode_minus_quote_is_trusted():
    """The model may write "-1.36" where the page prints "\u22121.36". Same number."""
    page = ["The change was small, t (18) = \u22121.36, p = 0.667."]
    res = an.analyze([raw(stat="-1.36", df1="18", p="= 0.667", quote=page[0])], page)
    assert res[0]["status"] == "inconsistent"


def test_other_dashes_used_as_minus():
    for dash in ("\u2013", "\u2012", "\ufe63", "\uff0d"):
        page = [f"t(82) = {dash}0.62, p = .950"]
        res = an.analyze([raw(stat=f"{dash}0.62", df1="82", p="= .950", quote=page[0])], page)
        assert res[0]["status"] == "inconsistent", dash


def test_unicode_minus_does_not_let_a_wrong_number_through():
    res = an.analyze([raw(stat="-0.63", df1="82", p="= .950", quote=MINUS_PAGES[0])], MINUS_PAGES)
    assert res[0]["status"] == "unverified_quote"


def test_regex_baseline_reads_unicode_minus_too():
    from recount import extract as ex
    items = ex.extract_rules(MINUS_PAGES)
    assert len(items) == 1 and items[0]["stat"] == "-0.62"
    assert an.analyze(items, MINUS_PAGES)[0]["status"] == "inconsistent"


def test_table_row_with_unicode_minus_is_a_row():
    from recount import extract as ex
    assert ex._is_row("Age 8.10 8.12 \u22120.47 .65")


# ---- sentences that run around a table (real papers r01, r07, r08) -------------------

TABLE_PAGE = ["Scores were compared across the two\n"
              "Table 2. Group means.\n"
              "Item M SD n\n"
              "Focus 3.12 0.80 25\n"
              "Speed 2.40 1.10 25\n"
              "groups, t(48) = 2.05, p = .046, as planned. Next we turn to recall."]


def test_sentence_split_by_a_table_is_found_when_the_splitter_built_it():
    """snippets() takes the table out and joins the prose around it. Its quote must be trusted."""
    from recount import extract as ex
    sn = [s for s in ex.snippets(TABLE_PAGE) if "t(48)" in s["text"]]
    assert len(sn) == 1 and "two groups" in sn[0]["text"]
    res = an.analyze([raw(stat="2.05", df1="48", p="= .046", quote=sn[0]["text"])], TABLE_PAGE)
    assert res[0]["page"] == 1 and res[0]["status"] == "ok"


def test_joined_lines_must_keep_page_order():
    quote = "groups, t(48) = 2.05, p = .046, as planned. Scores were compared across the two"
    res = an.analyze([raw(stat="2.05", df1="48", p="= .046", quote=quote)], TABLE_PAGE)
    assert res[0]["status"] == "unverified_quote"


def test_joined_lines_must_be_whole_lines():
    """Skipping part of a line in the middle (here "Speed 2.40") is not allowed."""
    quote = "Scores were compared across the two 1.10 25 groups, t(48) = 2.05, p = .046"
    res = an.analyze([raw(stat="2.05", df1="48", p="= .046", quote=quote)], TABLE_PAGE)
    assert res[0]["status"] == "unverified_quote"


def test_made_up_text_between_real_lines_is_not_trusted():
    quote = "Scores were compared across the two samples groups, t(48) = 2.05, p = .046"
    res = an.analyze([raw(stat="2.05", df1="48", p="= .046", quote=quote)], TABLE_PAGE)
    assert res[0]["status"] == "unverified_quote"
