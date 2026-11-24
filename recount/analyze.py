"""Run the checks on extracted items and attach page numbers."""
from __future__ import annotations
import re
from . import extract as ex
from .stats import check_p, grim_possible, p_value, decimals


def _squash(s: str) -> str:
    return re.sub(r"\s+", "", ex.unify_minus(s or "")).lower()


def _pieces_in_line_order(q: str, page: str) -> bool:
    """True if the squashed quote is made of the page's own lines, in page order, with other
    lines left out between them: the end of one line, then whole lines, then the start of one.

    The snippet splitter takes table rows, their headers and captions out of the running text
    before it cuts sentences, so a sentence that runs around a table is no longer one piece
    of the page text (found on real papers r01, r07, r08). Every piece must still be real
    page text, whole lines, in order; a made-up quote does not pass."""
    lines = [s for s in (_squash(x) for x in page.splitlines()) if s]
    anchor = q[:8]
    for i, line in enumerate(lines):
        starts = set(range(max(0, len(line) - 8), len(line)))
        j = line.find(anchor)
        while j != -1:
            starts.add(j)
            j = line.find(anchor, j + 1)
        for j in sorted(starts):
            head = line[j:]
            if not q.startswith(head) or len(head) == len(q):
                continue
            pos = len(head)
            for nxt in lines[i + 1:]:
                rest = q[pos:]
                if rest.startswith(nxt):
                    pos += len(nxt)
                elif nxt.startswith(rest):
                    pos = len(q)
                if pos == len(q):
                    return True
    return False


def locate(quote: str, pages: list[str]) -> int | None:
    """Find the page that really contains the quote. A quote that is nowhere in the
    text means the extractor made it up, so the item is reported as unverified."""
    q = _squash(quote)
    if not q:
        return None
    for i, pg in enumerate(pages):
        if q in _squash(pg):
            return i + 1
    for i, pg in enumerate(pages):
        if _pieces_in_line_order(q, pg):
            return i + 1
    return None


def numbers_of(it: dict) -> list[str]:
    """The numbers the model copied, as printed. Each must appear in the quote."""
    if it["kind"] == "mean":
        return [it["mean_text"], str(it["n"])]
    out = [it["stat_text"], it["p_text"]]
    if not it.get("df_from_rule"):
        out += [it.get(k + "_text", str(it[k])) for k in ("df1", "df2") if it.get(k) is not None]
    return out


def _has_number(quote: str, num: str) -> bool:
    """True if `num` appears in the quote as a whole number token (".045" matches "0.045").

    Whole token means no digit or decimal point right before it and no digit, or decimal
    point plus digit, right after it: "15" is not in "15.49", "250" is not in "250.54".
    (Found on real papers r02 and r03: a regression row's SE was taken as the df.)"""
    num, quote = ex.unify_minus(num).strip(), ex.unify_minus(quote or "")
    n = num.lstrip("0") if num.startswith("0.") else num
    return re.search(r"(?<![\d.])0?" + re.escape(n) + r"(?!\.?\d)", quote) is not None


# A table row whose caption or column headers show it is a coefficient table (regression,
# mixed model: estimate, b, SE, beta) or a correlation table. Its numbers are coefficients,
# not a test with printed degrees of freedom, so such a row is not tested.
_COEF_CAPTION = re.compile(r"(?i)\b(regression|coefficients?|correlations?|intercorrelations?|"
                           r"mixed[- ]effects?\s+model|linear\s+model|estimates)\b")
_COEF_HEADER = {"b", "β", "beta", "se", "s.e.", "estimate", "estimates", "coef", "coef.", "coefficient",
                "std.error", "std.err", "stderr", "b(se)", "β(se)"}


def coefficient_table(caption: str, header: str) -> bool:
    if _COEF_CAPTION.search(caption or ""):
        return True
    toks = {t.strip("(),;:").lower() for t in (header or "").split()}
    return bool(toks & _COEF_HEADER)


# GRIM only makes sense for a mean of whole-number scores. It is run only when the sentence,
# or the table caption and headers, say the scores are ratings on a scale or counts.
_INT_SCALE = re.compile(r"(?i)(\b\d+\s*-?\s*point\b|\blikert\b|\bratings?\b|\brated\b|"
                        r"\bscored\s+(?:from|on)\b|\bnumber\s+of\b|\bcounts?\b)")


# The test the model names must be printed in the snippet (or its table caption and headers),
# the same way every copied number must be: "b = -772.03, SE = 250.54, p = .003" has no t.
_TEST_NAME = {"t": re.compile(r"(?<![A-Za-z])t(?![A-Za-z])"),
              "F": re.compile(r"(?<![A-Za-z])F(?![A-Za-z])"),
              "chi2": re.compile(r"(?i)χ|chi|(?<![A-Za-z])X\s*(?:2|²)"),
              "z": re.compile(r"(?<![A-Za-z])[zZ](?![A-Za-z])"),
              "r": re.compile(r"(?<![A-Za-z])r(?![A-Za-z])")}


def test_named(test: str, text: str) -> bool:
    rx = _TEST_NAME.get(test)
    return rx is None or bool(rx.search(text or ""))


def whole_number_scale(text: str) -> bool:
    return bool(_INT_SCALE.search(text or ""))


def _contexts(pages: list[str]) -> dict:
    """Squashed snippet text -> (caption, header) of the table it came from, if any."""
    out = {}
    for sn in ex.snippets(pages):
        if sn["caption"] or sn["header"]:
            out[_squash(sn["text"])] = (sn["caption"], sn["header"])
    return out


def analyze(raw_items: list[dict], pages: list[str], alpha: float = 0.05) -> list[dict]:
    results = []
    ctx = _contexts(pages)
    for raw in raw_items:
        it = ex.normalize(raw)
        if it is None:
            results.append({"status": "unreadable", "quote": raw.get("quote", ""), "page": None,
                            "note": "could not read the numbers", "kind": "test"})
            continue
        page = locate(it["quote"], pages)
        rec = dict(it)
        rec["page"] = page
        rec["source"] = raw.get("source")   # union mode: "rules" or "model"
        if page is None:
            rec["status"] = "unverified_quote"
            rec["note"] = "the quoted text is not in the document"
            results.append(rec)
            continue
        missing = [t for t in numbers_of(it) if not _has_number(it["quote"], t)]
        if missing:
            rec["status"] = "unverified_quote"
            rec["note"] = "the model gave numbers that are not in the quoted text: " + ", ".join(missing)
            results.append(rec)
            continue
        caption, header = ctx.get(_squash(it["quote"]), ("", ""))
        if it["kind"] == "mean" and not whole_number_scale(" ".join((it["quote"], caption, header))):
            rec["status"] = "unchecked"
            rec["note"] = "GRIM is run only when the text says the scores are whole numbers (a rating scale or a count)"
            results.append(rec)
            continue
        if it["kind"] == "test" and not test_named(it["test"], " ".join((it["quote"], caption, header))):
            rec["status"] = "unverified_quote"
            rec["note"] = f"the model called this a {it['test']} test, but no {it['test']} is printed there"
            results.append(rec)
            continue
        if it["kind"] == "test" and coefficient_table(caption, header):
            rec["status"] = "unchecked"
            rec["note"] = "row of a coefficient or correlation table: not a test with printed degrees of freedom"
            results.append(rec)
            continue
        if it["kind"] == "mean":
            ok = grim_possible(it["mean"], it["n"], decimals(it["mean_text"]))
            rec["status"] = "ok" if ok else "grim_error"
            if not ok:
                rec["note"] = "no whole-number total gives this mean with this sample size"
            results.append(rec)
            continue
        c = check_p(it, alpha)
        rec.update(status=c.status, p_computed=c.p_computed, p_low=c.p_low, p_high=c.p_high,
                   note=c.note)
        results.append(rec)
    return results


FLAGS = ("inconsistent", "decision_error", "grim_error")


def summary(results: list[dict]) -> dict:
    n = len(results)
    flagged = [r for r in results if r["status"] in FLAGS]
    return {"results": n, "flagged": len(flagged),
            "decision_errors": sum(r["status"] == "decision_error" for r in results),
            "grim": sum(r["status"] == "grim_error" for r in results),
            "unverified": sum(r["status"] in ("unverified_quote", "unreadable") for r in results)}
