import json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from recount import analyze as an


PAGES = ["Intro text.", "The effect was t(24) = 2.89, p = .030 in the main sample.\n"
                       "The mean rating on the 5-point scale was M = 3.47 (n = 25)"]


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
    q = "The mean rating on the 5-point scale was M = 3.47 (n = 25)"
    res = an.analyze([{"kind": "mean", "mean": "3.47", "n": "25", "quote": q}], PAGES)
    assert res[0]["status"] == "grim_error"


def test_unreadable_item():
    res = an.analyze([{"kind": "test", "test": "t", "stat": "x"}], PAGES)
    assert res[0]["status"] == "unreadable"


def test_mean_with_zero_n_is_unreadable_not_a_crash():
    """Real paper r02: the model copied a mean with n = 0. That must not stop the whole report."""
    res = an.analyze([{"kind": "mean", "mean": "3.10", "n": "0", "quote": "x"}], PAGES)
    assert res[0]["status"] == "unreadable"


import pytest


@pytest.mark.parametrize("name", ["results", "results_posthoc_1_minus", "results_posthoc_2_minus_and_tables",
                                  "results_posthoc_3_rules_and_union"])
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


# ---- false alarms on real papers (post-hoc, general rules) -----------------------------

def test_df_must_be_a_whole_token_not_part_of_a_decimal():
    """Real paper r02: a regression row (estimate, SE, t, p) was read with df 15 from SE 15.49."""
    page = ["SSE 46.96 15.49 3.03 0.003"]
    res = an.analyze([{"kind": "test", "test": "chi2", "stat": "46.96", "df1": "15", "df2": None,
                       "p": "= 0.003", "quote": page[0]}], page)
    assert res[0]["status"] == "unverified_quote"


def test_welch_decimal_df_is_still_a_whole_token():
    page = ["This difference was significant, t(88.9) = 9.12, p < 0.001."]
    res = an.analyze([raw(stat="9.12", df1="88.9", p="< 0.001", quote=page[0])], page)
    assert res[0]["status"] == "ok"


def test_named_test_must_be_printed():
    """Real paper r03: "b = -772.03, SE = 250.54, p = 0.003" has no t, so it is not a t test."""
    page = ["Though predictors of performance (b = −772.03, SE = 250.54, p = 0.003)"]
    res = an.analyze([raw(stat="-772.03", df1="250.54", p="= 0.003", quote=page[0])], page)
    assert res[0]["status"] == "unverified_quote"


COEF_PAGE = ["Table 1 Final linear mixed effect model for grip strength.\n"
             "Predictor Estimate SE t p\n"
             "SSE 46.96 15.49 3.03 0.003\n"
             "Mindfulness 79.56 26.61 2.99 0.003"]


def test_row_of_a_coefficient_table_is_not_tested():
    res = an.analyze([{"kind": "test", "test": "t", "stat": "3.03", "df1": None, "df2": None,
                       "p": "= 0.003", "quote": "SSE 46.96 15.49 3.03 0.003"}], COEF_PAGE)
    assert res[0]["status"] == "unchecked"
    assert an.summary(res)["flagged"] == 0


def test_group_means_table_is_still_tested():
    page = ["Table 2. Group comparisons (df = 2n - 2).\nItem M SD n t p\nFocus 3.12 0.80 25 2.05 .046"]
    res = an.analyze([{"kind": "test", "test": "t", "stat": "2.05", "df1": None, "df2": None, "n": "25",
                       "df_rule": "2n - 2", "p": "= .046", "quote": "Focus 3.12 0.80 25 2.05 .046"}], page)
    assert res[0]["status"] == "ok"


def test_grim_needs_whole_number_scores():
    """GRIM is only meaningful for whole-number scores (ratings, counts). Real paper r06
    printed a correlation table whose means of continuous scores were flagged."""
    page = ["Reaction times were M = 3.47 (n = 25) in the first block."]
    res = an.analyze([{"kind": "mean", "mean": "3.47", "n": "25", "quote": page[0]}], page)
    assert res[0]["status"] == "unchecked"
    page = ["Items were rated on a 1 to 7 Likert scale, M = 3.47 (n = 25)."]
    res = an.analyze([{"kind": "mean", "mean": "3.47", "n": "25", "quote": page[0]}], page)
    assert res[0]["status"] == "grim_error"


# ---- union mode: rules first, the model fills the gaps ---------------------------------

UNION_PAGES = ["Groups differed, t(38) = 2.58, p = .014, as expected. "
               "A simple-effects test gave a t statistic of 2.58 on 38 degrees of freedom (p = .006). "
               "Both groups were tested, t(40) = 2.10, p = .042, d = 0.6."]


def test_union_sends_only_unread_snippets_to_the_model_and_rules_win_ties():
    from recount import extract as ex
    asked = []

    def chat(messages):
        asked.append(messages[-1]["content"])
        return json.dumps({"items": [
            {"kind": "test", "test": "t", "stat": "2.58", "df1": "38", "df2": None, "p": "= .006"},
            {"kind": "test", "test": "t", "stat": "2.10", "df1": "40", "df2": None, "p": "= .042"}]})

    items = ex.extract_union(UNION_PAGES, chat=chat)
    assert len(asked) == 1 and "2.58 on 38" in asked[0]
    src = sorted((i["source"], i["stat"], i["p"].replace(" ", "")) for i in items)
    assert src == [("model", "2.58", "=.006"), ("rules", "2.10", "=.042"), ("rules", "2.58", "=.014")]
    res = an.analyze(items, UNION_PAGES)
    assert [r["status"] for r in res if r.get("stat") == 2.58 and r["p_reported"] == 0.006] == ["inconsistent"]


def test_union_from_replay_equals_live_on_the_same_snippets():
    from recount import extract as ex
    replay = [{"kind": "test", "test": "t", "stat": "2.58", "df1": "38", "df2": None, "p": "= .006",
               "quote": s["text"]} for s in ex.snippets(UNION_PAGES)]
    items = ex.extract_union(UNION_PAGES, replay=replay)
    assert sum(i["source"] == "model" for i in items) == 1
