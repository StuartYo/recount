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
        out += [str(it[k]) for k in ("df1", "df2") if it.get(k) is not None]
    return out


def _has_number(quote: str, num: str) -> bool:
    """True if `num` appears in the quote as a whole number token (".045" matches "0.045")."""
    num, quote = ex.unify_minus(num).strip(), ex.unify_minus(quote or "")
    n = num.lstrip("0") if num.startswith("0.") else num
    return re.search(r"(?<![\d.])0?" + re.escape(n) + r"(?![\d])", quote) is not None


def analyze(raw_items: list[dict], pages: list[str], alpha: float = 0.05) -> list[dict]:
    results = []
    for raw in raw_items:
        it = ex.normalize(raw)
        if it is None:
            results.append({"status": "unreadable", "quote": raw.get("quote", ""), "page": None,
                            "note": "could not read the numbers", "kind": "test"})
            continue
        page = locate(it["quote"], pages)
        rec = dict(it)
        rec["page"] = page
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
