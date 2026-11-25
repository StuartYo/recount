"""Exact recomputation of reported statistics. No model is involved here."""
from __future__ import annotations
import math
from dataclasses import dataclass
from scipy import stats as sp


def p_value(test: str, stat: float, df1=None, df2=None, tails: int = 2) -> float:
    """Return the p-value for a reported test statistic."""
    if test == "t":
        p = sp.t.sf(abs(stat), df1) * 2
    elif test == "F":
        p = sp.f.sf(stat, df1, df2)
    elif test == "chi2":
        p = sp.chi2.sf(stat, df1)
    elif test == "z":
        p = sp.norm.sf(abs(stat)) * 2
    elif test == "r":
        # df1 = N - 2
        t = stat * math.sqrt(df1 / max(1e-12, 1 - stat * stat))
        p = sp.t.sf(abs(t), df1) * 2
    else:
        raise ValueError(f"unsupported test: {test}")
    if tails == 1 and test in ("t", "z", "r"):
        p = p / 2
    return float(p)


def decimals(text: str) -> int:
    s = str(text).strip().lower().lstrip("<>=≤≥ ").split("e")[0]
    return len(s.split(".")[1]) if "." in s else 0


def exponent(text: str) -> int:
    """Power of ten of a number printed in scientific notation ("2.87e-9" -> -9), else 0."""
    s = str(text).strip().lower()
    try:
        return int(s.split("e")[1]) if "e" in s else 0
    except ValueError:
        return 0


@dataclass
class Check:
    status: str          # ok | inconsistent | decision_error | unchecked
    p_computed: float | None
    p_low: float | None
    p_high: float | None
    note: str = ""


def check_p(item: dict, alpha: float = 0.05) -> Check:
    """Compare the reported p with the range implied by the rounded statistic.

    The statistic is printed to some number of decimals, so the true value lies
    in a half-unit interval. A reported p is consistent if it can come from any
    value in that interval after rounding to its own printed decimals.
    """
    test = item.get("test")
    try:
        stat = float(item["stat"])
        p_rep = float(item["p_reported"])
    except (KeyError, TypeError, ValueError):
        return Check("unchecked", None, None, None, "missing statistic or p")
    rel = item.get("p_relation", "=")
    sdec = item.get("stat_decimals")
    if sdec is None:
        sdec = decimals(item.get("stat_text", str(item["stat"])))
    pdec = item.get("p_decimals")
    if pdec is None:
        pdec = decimals(item.get("p_text", str(item["p_reported"])))
    tails = int(item.get("tails", 2) or 2)
    df1, df2 = item.get("df1"), item.get("df2")
    if test in ("t", "chi2", "r") and df1 is None:
        return Check("unchecked", None, None, None, "degrees of freedom missing")
    if test == "F" and (df1 is None or df2 is None):
        return Check("unchecked", None, None, None, "degrees of freedom missing")
    if any(d is not None and d < 1 for d in (df1, df2)):
        return Check("unchecked", None, None, None, "degrees of freedom below 1: probably another number was copied as df")
    h = 0.5 * 10 ** (-sdec)
    try:
        ps = [p_value(test, stat + d, df1, df2, tails) for d in (-h, 0.0, h)]
    except ValueError as e:
        return Check("unchecked", None, None, None, str(e))
    if any(math.isnan(x) for x in ps):
        return Check("unchecked", None, None, None, "p could not be computed from these numbers")
    p_comp = ps[1]
    lo, hi = min(ps), max(ps)
    u = 0.5 * 10 ** (-pdec + exponent(item.get("p_text", "")))
    if rel == "=":
        ok = (p_rep - u) <= hi and (p_rep + u) >= lo
    elif rel == "<":
        ok = lo < p_rep
    elif rel == ">":
        ok = hi > p_rep
    else:
        return Check("unchecked", p_comp, lo, hi, f"relation {rel}")
    if ok:
        return Check("ok", p_comp, lo, hi)
    sig_rep = (p_rep <= alpha) if rel in ("=", "<") else (p_rep >= alpha and False)
    if rel == ">":
        sig_rep = False
    sig_true = p_comp < alpha
    if sig_rep != sig_true:
        return Check("decision_error", p_comp, lo, hi,
                     "the recomputed p is on the other side of %.2f" % alpha)
    return Check("inconsistent", p_comp, lo, hi)


def grim_possible(mean: float, n: int, mean_decimals: int | None = None, items: int = 1) -> bool:
    """GRIM test (Brown & Heathers 2017): can this mean come from n integer scores?"""
    if mean_decimals is None:
        mean_decimals = decimals(str(mean))
    total_n = n * items
    target = round(mean, mean_decimals)
    c = round(mean * total_n)
    for s in (c - 1, c, c + 1):
        if round_half_up(s / total_n, mean_decimals) == round_half_up(target, mean_decimals):
            return True
    return False


def round_half_up(x: float, d: int) -> float:
    q = 10 ** d
    return math.floor(x * q + 0.5 + 1e-9) / q
