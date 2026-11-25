"""Checks for the recomputation code. Expected p-values come from scipy and were
cross-checked against printed tables (t(28)=2.10 two-sided p = .0449)."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import pytest
from recount.stats import p_value, check_p, grim_possible, decimals, round_half_up
from recount import extract as ex


def test_p_value_known_values():
    assert p_value("t", 2.10, 28) == pytest.approx(0.0449, abs=5e-4)
    assert p_value("F", 4.00, 1, 30) == pytest.approx(0.0546, abs=5e-4)
    assert p_value("chi2", 3.84, 1) == pytest.approx(0.0500, abs=5e-4)
    assert p_value("z", 1.96) == pytest.approx(0.0500, abs=5e-4)
    # r with df = N - 2: r(28) = .36 gives t = 2.042, p about .051
    assert p_value("r", 0.36, 28) == pytest.approx(0.0506, abs=1e-3)


def test_one_tailed_halves():
    assert p_value("t", 2.10, 28, tails=1) == pytest.approx(p_value("t", 2.10, 28) / 2)


def test_unknown_test_raises():
    with pytest.raises(ValueError):
        p_value("q", 1.0, 3)


def item(test, stat, df1, df2, p, rel="="):
    return {"test": test, "stat": float(stat), "stat_text": stat, "df1": df1, "df2": df2,
            "p_reported": float(p), "p_text": p, "p_relation": rel}


def test_consistent_result_passes():
    assert check_p(item("t", "2.10", 28, None, ".045")).status == "ok"


def test_rounding_tolerance():
    # t = 2.05 could be anything in [2.045, 2.055]; p = .049 or .050 are both possible
    assert check_p(item("t", "2.05", 28, None, ".050")).status == "ok"


def test_inconsistent_same_side():
    c = check_p(item("t", "2.89", 24, None, ".030"))
    assert c.status == "inconsistent"
    assert c.p_computed == pytest.approx(0.008, abs=1e-3)


def test_decision_error_flips_significance():
    # true p about .022, reported as not significant
    c = check_p(item("F", "5.63", 1, 27, ".058"))
    assert c.status == "decision_error"


def test_less_than_relation():
    assert check_p(item("r", ".47", 98, None, ".001", "<")).status == "ok"
    assert check_p(item("t", "1.20", 40, None, ".001", "<")).status != "ok"


def test_missing_df_is_unchecked():
    assert check_p(item("t", "2.10", None, None, ".045")).status == "unchecked"
    assert check_p(item("F", "2.10", 2, None, ".045")).status == "unchecked"


def test_grim():
    assert grim_possible(3.48, 25)          # 87 / 25
    assert not grim_possible(3.47, 25)      # no integer total gives 3.47
    assert grim_possible(4.01, 100)


def test_decimals_and_rounding():
    assert decimals("2.10") == 2
    assert decimals("< .001") == 3
    assert decimals("12") == 0
    assert round_half_up(0.125, 2) == 0.13


def test_normalize_strings():
    out = ex.normalize({"kind": "test", "test": "t", "stat": "2.10", "df1": "28", "df2": None,
                        "p": "p = .045", "quote": "t(28) = 2.10, p = .045"})
    assert out["stat"] == 2.10 and out["df1"] == 28 and out["p_relation"] == "="
    assert out["p_text"] == ".045"
    lt = ex.normalize({"kind": "test", "test": "r", "stat": ".47", "df1": "98", "p": "< .001", "quote": "x"})
    assert lt["p_relation"] == "<"


def test_normalize_rejects_bad_items():
    assert ex.normalize({"kind": "test", "test": "t", "stat": "abc", "df1": "3", "p": "= .1"}) is None
    assert ex.normalize({"kind": "test", "test": "t", "stat": "2", "df1": "3", "p": "n.s."}) is None
    assert ex.normalize({"kind": "test", "test": "r", "stat": ".3", "df1": None, "p": "= .1"}) is None


def test_rules_extractor_reads_apa_only():
    pages = ["We found t(24) = 2.89, p = .008 and F(1, 27) = 5.63, p = .058.",
             "a t statistic of 3.03 on 58 degrees of freedom (p = .004)"]
    items = ex.extract_rules(pages)
    assert {i["test"] for i in items} == {"t", "F"}
    assert len(items) == 2  # the non-APA sentence is missed, by design


def test_snippets_split_prose_and_rows():
    page = ("Intro. The main result was a t statistic of 2.06 on 58 degrees of freedom (p =\n.044).\n"
            "The second comparison gave: F = 6.91 with 3 and 27 degrees of freedom, p = .013.\n"
            "Table 2. Secondary outcomes.\nOutcome df t p\nOutcome A 38 2.04 .048\n"
            "The mean rating was M = 3.35 (n = 24).")
    sn = ex.snippets([page])
    texts = [s["text"] for s in sn]
    assert "Outcome A 38 2.04 .048" in texts
    row = next(s for s in sn if s["text"].startswith("Outcome A"))
    assert row["caption"].startswith("Table 2") and row["header"] == "Outcome df t p"
    assert any("(p = .044)" in t for t in texts)          # result broken across a line is joined
    assert any(t.startswith("The second comparison") for t in texts)
    assert len(sn) == 4


def test_df_rule_is_applied_by_code():
    out = ex.normalize({"kind": "test", "test": "t", "stat": "2.05", "df1": None, "p": "= .046",
                        "n": "25", "df_rule": "df = 2n - 2"})
    assert out["df1"] == 48 and out["df_from_rule"] == "2n-2"


def test_key_label_reads_one_sided_both_ways_and_scientific_p():
    """eval/score_real.py labels the hand-made keys. A one-sided p may be for either direction."""
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
    from eval.score_real import label
    k = dict(test="t", stat="0.52", df1="295", df2=None, p_rel="=", p=".698", tail="one")
    assert label(k)[0] == "ok"
    assert label(dict(k, tail="two"))[0] == "inconsistent"
    sci = dict(test="t", stat="5.94", df1="5201", df2=None, p_rel="=", p="3.04e-9", tail="two")
    assert label(sci)[0] == "ok"
    assert label(dict(sci, p="2.87e-9"))[0] == "inconsistent"
    assert label(dict(test="r", stat=".36", df1="28", df2=None, p_rel="=", p=".051"))[0] == "ok"


def test_p_in_scientific_notation_is_read_whole():
    """real2 paper s02 (post-hoc): the rules cut "p = 2.87e-9" to "p = 2.87", a false decision error."""
    page = ["lower than chance [t(5201) = 5.94, p = 3.04e-9; and so on]"]
    items = ex.extract_rules(page)
    assert len(items) == 1 and items[0]["p"].endswith("3.04e-9")
    from recount import analyze as an
    assert an.analyze(items, page)[0]["status"] == "ok"
    bad = ["lower than chance [t(5201) = 5.94, p = 2.87e-9; and so on]"]
    assert an.analyze(ex.extract_rules(bad), bad)[0]["status"] == "inconsistent"


def test_df_below_one_is_not_checked():
    # s05 (real2): an effect size d = 0.65 was copied as df and cut to 0; that gave p = NaN and a false flag
    c = check_p({"test": "t", "stat": 2.74, "stat_text": "2.74", "df1": 0, "p_reported": 0.008,
                 "p_text": ".008", "p_relation": "="})
    assert c.status == "unchecked" and c.p_computed is None
