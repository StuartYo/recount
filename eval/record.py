"""Run the language model on every evaluation PDF and save its raw output.

Two runs per document, same model, same settings (temperature 0, seed 7):
  extract     Recount's job for the model: copy the numbers out of each snippet
  pure_model  the control: give the model the whole page and ask it to find the errors itself
The saved files are the "replay": the demo and run_eval.py read them, so nobody needs
the model to reproduce the numbers. Needs RECOUNT_LLM_URL (see README).

  python eval/record.py dev        -> data/replay/extract_dev.json, pure_dev.json
  python eval/record.py holdout    -> data/replay/extract_holdout.json, pure_holdout.json
  python eval/record.py real       -> the 8 open-access papers (data/real)
  python eval/record.py holdout2   -> the second synthetic holdout set (data/holdout2)
  python eval/record.py real2      -> the second set of real papers (data/real2, key frozen first)
"""
import json, os, pathlib, sys, time, urllib.request
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from recount import extract as ex
from recount.pdf import read_pages

SETS = {"dev": ROOT / "data" / "corpus", "holdout": ROOT / "data" / "holdout",
        "real": ROOT / "data" / "real", "holdout2": ROOT / "data" / "holdout2", "real2": ROOT / "data" / "real2"}
OUT = ROOT / "data" / "replay"

PURE_PROMPT = """You are checking the statistics in a research report. For every reported test
result (t, F, chi-square, z, r), work out whether the reported p-value is consistent with the test
statistic and degrees of freedom (two-tailed; allow for rounding). For every mean reported with a
sample size of whole-number ratings, work out whether that mean is possible (the GRIM test).
Return only JSON: {"errors": [...]} listing ONLY the results that are wrong. Shapes:
{"kind":"test","stat":"2.11","p":".017","reason":"..."} or {"kind":"mean","mean":"3.39","n":"30","reason":"..."}
Copy stat, p, mean and n exactly as printed. If nothing is wrong, return {"errors": []}."""


def model_info():
    url = os.environ["RECOUNT_LLM_URL"].replace("/chat/completions", "/models")
    try:
        with urllib.request.urlopen(url, timeout=10) as r:
            return pathlib.Path(json.load(r)["data"][0]["id"]).name
    except Exception:
        return os.environ.get("RECOUNT_LLM_MODEL", "unknown")


def main(which):
    folder = SETS[which]
    docs = [m["id"] for m in json.loads((folder / "manifest.json").read_text())]
    extract, pure = {}, {}
    t0 = time.time()
    for d in docs:
        pages = read_pages(str(folder / f"{d}.pdf"))
        t = time.time()
        extract[d] = ex.extract_llm(pages)
        t_ext = time.time() - t
        t = time.time()
        try:
            raw = ex._chat([{"role": "system", "content": PURE_PROMPT},
                            {"role": "user", "content": "\n\n".join(pages)}])
        except Exception as e:   # e.g. a long paper over the context window: record it, go on
            raw = f"ERROR {type(e).__name__}: {e}"
        try:
            errs = json.loads(raw).get("errors", [])
        except (json.JSONDecodeError, AttributeError):
            errs = []
        pure[d] = {"errors": [e for e in errs if isinstance(e, dict)], "raw": raw}
        print(f"{d}: {len(extract[d])} items in {t_ext:.1f}s, pure model flagged {len(pure[d]['errors'])} "
              f"in {time.time() - t:.1f}s", flush=True)
    meta = {"model": model_info(), "endpoint": "llama.cpp llama-server (local)",
            "temperature": 0, "seed": 7, "recorded": time.strftime("%Y-%m-%d %H:%M"),
            "seconds": round(time.time() - t0, 1)}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"extract_{which}.json").write_text(json.dumps({"meta": meta, "docs": extract}, indent=1), encoding="utf8")
    (OUT / f"pure_{which}.json").write_text(json.dumps({"meta": meta, "docs": pure}, indent=1), encoding="utf8")
    print(json.dumps(meta))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "dev")
