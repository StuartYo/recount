"""Extraction: find every reported statistic in page text.

Three interchangeable extractors return the same JSON shape:
  rules   plain regular expressions for the one fixed APA style (a statcheck-like baseline)
  replay  a saved model output (so the demo needs no key)
  live    any OpenAI-compatible chat endpoint (RECOUNT_LLM_URL / _KEY / _MODEL)
  union   the rules read first; the model reads only the snippets the rules left unread,
          and when both read the same result the rules' reading is kept
The model only copies numbers as printed. It never computes anything.
"""
from __future__ import annotations
import json, os, re, urllib.request

SYSTEM_PROMPT = """You copy statistics out of one snippet of a research report into JSON.
Copy every number exactly as printed, as a string. Never compute, round, correct or guess.
Return only JSON: {"items": [...]}. Item shapes:
  test: {"kind":"test","test":"t","stat":"2.10","df1":"28","df2":null,"p":"= .045"}
        test is one of: t, F, chi2, z, r. F has df1 and df2. z has no df.
        p keeps its sign as printed, for example "= .045" or "< .001".
  mean: {"kind":"mean","mean":"3.47","n":"25"}
If the snippet has no test result and no mean with a sample size, return {"items": []}.
If a field is not printed, use null."""

FEW_SHOT = [
    ("Compared with controls, scores rose, t(38) = 2.31, p = .026, and the gain held, F(2, 57) = 3.90, p = .026.",
     {"items": [{"kind": "test", "test": "t", "stat": "2.31", "df1": "38", "df2": None, "p": "= .026"},
                {"kind": "test", "test": "F", "stat": "3.90", "df1": "2", "df2": "57", "p": "= .026"}]}),
    ("We report an F ratio of 4.10 (1, 96 df; p = .046) and a chi-square of 7.20 with 2 df (p = .027).",
     {"items": [{"kind": "test", "test": "F", "stat": "4.10", "df1": "1", "df2": "96", "p": "= .046"},
                {"kind": "test", "test": "chi2", "stat": "7.20", "df1": "2", "df2": None, "p": "= .027"}]}),
    ("a correlation of r = .31 (df = 48, p = .028); Z = 2.20, p = .028; F = 3.10 with 2 and 40 degrees of freedom, p = .056",
     {"items": [{"kind": "test", "test": "r", "stat": ".31", "df1": "48", "df2": None, "p": "= .028"},
                {"kind": "test", "test": "z", "stat": "2.20", "df1": None, "df2": None, "p": "= .028"},
                {"kind": "test", "test": "F", "stat": "3.10", "df1": "2", "df2": "40", "p": "= .056"}]}),
    ("[table caption] Table 1. Means and t tests (df = 2n - 2).\n[column headers] Item M SD n t p\n[row] Focus 3.12 0.80 25 2.05 .046",
     {"items": [{"kind": "mean", "mean": "3.12", "n": "25"},
                {"kind": "test", "test": "t", "stat": "2.05", "df1": None, "df2": None, "p": "= .046",
                 "n": "25", "df_rule": "2n - 2"}]}),
    ("[table caption] Table 4. Paired t tests.\n[column headers] Task df t p\n[row] Task B 18 1.62 .122",
     {"items": [{"kind": "test", "test": "t", "stat": "1.62", "df1": "18", "df2": None, "p": "= .122"}]}),
    ("Mean satisfaction was M = 4.20 (n = 30). Participants came from two schools.",
     {"items": [{"kind": "mean", "mean": "4.20", "n": "30"}]}),
]

# Minus signs that PDFs and journals print instead of the ASCII hyphen-minus "-":
# U+2212 minus, U+2012 figure dash, U+2013 en dash, U+2014 em dash, U+2010/2011 hyphens,
# U+FE63 small hyphen-minus, U+FF0D full-width hyphen-minus.
MINUS_SIGNS = "\u2212\u2012\u2013\u2014\u2010\u2011\ufe63\uff0d"
_MINUS_TABLE = str.maketrans({c: "-" for c in MINUS_SIGNS})


def unify_minus(s):
    """Write every minus-like dash as "-" so float() and the number checks can read it."""
    return s if s is None else str(s).translate(_MINUS_TABLE)


_DF_RULES = {"2n-2": lambda n: 2 * n - 2, "n-1": lambda n: n - 1, "n-2": lambda n: n - 2}


def _clean(s):
    return None if s is None else unify_minus(s).strip()


def normalize(item: dict) -> dict | None:
    """Turn the model's strings into the numbers the checker needs."""
    try:
        if item.get("kind") == "mean":
            n = int(float(item["n"]))
            if n <= 0:   # found on a real paper: the model copied "n = 0"; nothing to check
                return None
            return {"kind": "mean", "mean": float(_clean(item["mean"])), "mean_text": _clean(item["mean"]),
                    "n": n, "quote": item.get("quote", "")}
        out = {"kind": "test", "test": item["test"], "quote": item.get("quote", "")}
        stat_text = _clean(item["stat"]).lstrip("=")
        out["stat"] = float(stat_text)
        out["stat_text"] = stat_text.strip()
        for k in ("df1", "df2"):
            v = _clean(item.get(k))
            out[k] = None if v in (None, "", "null") else int(float(v))
            if out[k] is not None:
                out[k + "_text"] = v   # as printed ("88.9" for a Welch df), for the number check
        rule = re.sub(r"\s+", "", str(item.get("df_rule") or "")).lower().replace("df=", "")
        if out["df1"] is None and rule in _DF_RULES and item.get("n") not in (None, ""):
            out["df1"] = _DF_RULES[rule](int(float(item["n"])))   # arithmetic done here, not by the model
            out["df_from_rule"] = rule
        ptxt = _clean(item["p"]).replace("p", "").strip()
        m = re.match(r"^(<=|>=|=|<|>|≤|≥)?\s*([0-9]*\.?[0-9]+(?:[eE]-?[0-9]+)?)$", ptxt)
        if not m:
            return None
        rel = m.group(1) or "="
        out["p_relation"] = {"≤": "<", "≥": ">", "<=": "<", ">=": ">"}.get(rel, rel)
        out["p_text"] = m.group(2)
        out["p_reported"] = float(m.group(2))
        if out["test"] == "r" and out["df1"] is None:
            return None
        return out
    except (KeyError, ValueError, TypeError, AttributeError):
        return None


# ---- rules baseline: one APA style only ------------------------------------
_NUM = r"-?\d*\.?\d+"
# p in scientific notation ("p = 9.977e-112") is read whole; before, the rules cut it to "9.977"
# (found on real2 paper s02 in its one scored run: a post-hoc fix).
_P = r"p\s*([<>=])\s*(\d*\.\d+(?:[eE]-?\d+)?|\d+[eE]-?\d+)"
RULES = [
    ("t", re.compile(rf"\bt\s*\(\s*(\d+)\s*\)\s*=\s*({_NUM})\s*,\s*{_P}")),
    ("F", re.compile(rf"\bF\s*\(\s*(\d+)\s*,\s*(\d+)\s*\)\s*=\s*({_NUM})\s*,\s*{_P}")),
    ("chi2", re.compile(rf"(?:χ|X|x)\s*[²2]\s*\(\s*(\d+)(?:\s*,\s*N\s*=\s*\d+)?\s*\)\s*=\s*({_NUM})\s*,\s*{_P}")),
    ("r", re.compile(rf"\br\s*\(\s*(\d+)\s*\)\s*=\s*({_NUM})\s*,\s*{_P}")),
    ("z", re.compile(rf"\b[zZ]\s*=\s*({_NUM})\s*,\s*{_P}")),
]


def extract_rules(pages: list[str]) -> list[dict]:
    items = []
    text = unify_minus("\n".join(pages))
    for test, rx in RULES:
        for m in rx.finditer(text):
            g = m.groups()
            if test == "F":
                df1, df2, stat, rel, p = g
            elif test == "z":
                df1 = df2 = None; stat, rel, p = g
            else:
                df1, stat, rel, p = g; df2 = None
            items.append({"kind": "test", "test": test, "stat": stat, "df1": df1, "df2": df2,
                          "p": f"{rel} {p}", "quote": m.group(0)})
    return items


def load_replay(path: str, doc_id: str) -> list[dict]:
    with open(path, encoding="utf8") as f:
        return json.load(f).get(doc_id, [])


def _chat(messages: list[dict], max_tokens: int = 2048) -> str:
    url = os.environ.get("RECOUNT_LLM_URL")
    key = os.environ.get("RECOUNT_LLM_KEY", "")
    model = os.environ.get("RECOUNT_LLM_MODEL", "local")
    if not url:
        raise RuntimeError("Set RECOUNT_LLM_URL (an OpenAI-compatible /v1/chat/completions URL).")
    body = {"model": model, "temperature": 0, "seed": 7, "max_tokens": max_tokens,
            "response_format": {"type": "json_object"}, "messages": messages}
    req = urllib.request.Request(url, data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json",
                                          "Authorization": f"Bearer {key}"})
    with urllib.request.urlopen(req, timeout=600) as r:
        data = json.load(r)
    return data["choices"][0]["message"]["content"]


def parse_items(txt: str) -> list[dict]:
    txt = txt.strip()
    if txt.startswith("```"):
        txt = txt.strip("`").split(chr(10), 1)[-1]
    try:
        obj = json.loads(txt)
    except json.JSONDecodeError:
        return []
    items = obj.get("items", []) if isinstance(obj, dict) else obj
    return [i for i in items if isinstance(i, dict)]


# ---- snippets: code cuts the page, the model reads one snippet at a time ----------
_P_RX = re.compile(r"\bp\s*[<>=≤≥]\s*0?\.\d")
_MEAN_RX = re.compile(r"\bM\s*=\s*\d")
_NUMTOK = re.compile(r"^[-" + MINUS_SIGNS + r"]?\d*\.?\d+$")


def _is_row(line: str) -> bool:
    toks = line.split()
    nums = sum(bool(_NUMTOK.match(t)) for t in toks)
    # a table row is mostly bare numbers and has no "=" (prose like "F = 6.91 with 3 and 27 df" is not a row)
    return len(toks) >= 4 and nums >= 3 and nums * 2 >= len(toks) and "=" not in line


def snippets(pages: list[str]) -> list[dict]:
    """Split pages into sentences and table rows that may hold a result.
    A table row keeps its caption and column headers as context for the model."""
    out = []
    for pno, page in enumerate(pages, 1):
        lines = page.splitlines()
        prose, caption, header = [], "", ""
        for i, line in enumerate(lines):
            if _is_row(line):
                if i and not _is_row(lines[i - 1]) and not header:
                    header = lines[i - 1] if not lines[i - 1].lower().startswith("table") else ""
                out.append({"page": pno, "text": line.strip(), "caption": caption, "header": header})
                continue
            if line.lower().startswith("table"):
                caption, header = line.strip(), ""
                continue
            nxt = lines[i + 1] if i + 1 < len(lines) else ""
            if _is_row(nxt) and not line.lower().startswith("table"):
                header = line.strip()
                continue
            prose.append(line)
        text = " ".join(prose)
        for sent in re.split(r"(?<=[a-z0-9)\]])\.\s+(?=[A-Z])", text):
            if _P_RX.search(sent) or _MEAN_RX.search(sent):
                out.append({"page": pno, "text": sent.strip(), "caption": "", "header": ""})
    return out


def _prompt_for(sn: dict) -> str:
    if sn["caption"] or sn["header"]:
        return f"[table caption] {sn['caption']}\n[column headers] {sn['header']}\n[row] {sn['text']}"
    return sn["text"]


def _shots():
    shots = []
    for q, a in FEW_SHOT:
        shots += [{"role": "user", "content": q}, {"role": "assistant", "content": json.dumps(a)}]
    return shots


def extract_llm(pages: list[str], chat=None, only=None) -> list[dict]:
    """Model extraction. Each item carries the snippet as its quote; the page and the
    check that every copied number really is in the snippet are done by code.
    `only`: the snippets to read (default: every snippet of the pages)."""
    chat = chat or _chat
    shots = _shots()
    items = []
    for sn in (snippets(pages) if only is None else only):
        txt = chat([{"role": "system", "content": SYSTEM_PROMPT}, *shots,
                    {"role": "user", "content": _prompt_for(sn)}])
        for it in parse_items(txt):
            it["quote"] = sn["text"]
            it["page_hint"] = sn["page"]
            items.append(it)
    return items


# ---- union: rules first, the model fills the gaps ----------------------------------------
def _sq(s):
    return re.sub(r"\s+", "", unify_minus(s or "")).lower()


def _same_key(it):
    """(|statistic|, p) as numbers, to tell when the rules and the model read the same result."""
    try:
        st = abs(float(unify_minus(str(it.get("stat"))).strip().lstrip("=").strip()))
        p = float(re.sub(r"^[^0-9.]*", "", unify_minus(str(it.get("p")))).strip())
        return (round(st, 6), round(p, 6))
    except (TypeError, ValueError):
        return None


def union_plan(pages: list[str]) -> tuple[list[dict], list[dict]]:
    """Return (the rules' items, the snippets left for the model).

    A snippet goes to the model when it holds a mean, is a table row, or has more
    p-values than results the rules read inside it."""
    rules = extract_rules(pages)
    for it in rules:
        it["source"] = "rules"
    rq = [_sq(it["quote"]) for it in rules]
    todo = []
    for sn in snippets(pages):
        t = _sq(sn["text"])
        hits = sum(1 for q in rq if q and q in t)
        n_p = len(_P_RX.findall(sn["text"]))
        is_row = bool(sn["caption"] or sn["header"]) or _is_row(sn["text"])
        if _MEAN_RX.search(sn["text"]) or is_row or hits < max(1, n_p):
            todo.append(sn)
    return rules, todo


def merge_union(rules: list[dict], model_items: list[dict]) -> list[dict]:
    """Rules items first; a model item that repeats a result the rules read is dropped."""
    seen = {_same_key(it) for it in rules}
    out = list(rules)
    for it in model_items:
        it = dict(it, source="model")
        k = _same_key(it) if it.get("kind") == "test" else None
        if k is not None and k in seen:
            continue
        out.append(it)
    return out


def extract_union(pages: list[str], chat=None, replay: list[dict] | None = None) -> list[dict]:
    """Union mode. With `replay` (a saved model output of every snippet, as written by
    extract_llm) the model's reading of the left-over snippets is taken from it. Each snippet
    is its own request (same prompt, temperature 0), so this is the request live mode sends."""
    rules, todo = union_plan(pages)
    if replay is not None:
        keep = {sn["text"] for sn in todo}
        model_items = [dict(it) for it in replay if it.get("quote") in keep]
    else:
        model_items = extract_llm(pages, chat=chat, only=todo)
    return merge_union(rules, model_items)


def extract_live(pages: list[str]) -> list[dict]:
    """Ask the model to list results, one page at a time. It copies; it never computes."""
    items = []
    for page in pages:
        if not page.strip():
            continue
        txt = _chat([{"role": "system", "content": SYSTEM_PROMPT},
                     {"role": "user", "content": page}])
        items.extend(parse_items(txt))
    return items
