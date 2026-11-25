"""Recount web demo. Standard library only (plus the recount package).

  python app.py            -> http://127.0.0.1:8765

Reading is in union mode: the APA rules read first and the model reads only what they missed.
Sample reports use the saved model output (data/replay), so the demo needs no key and no model.
Your own PDF or text: if RECOUNT_LLM_URL points at an OpenAI-compatible endpoint (for example a
local llama.cpp server) the model fills in after the rules; otherwise only APA-style results are
read, and the page says so.
"""
from __future__ import annotations
import base64, json, os, pathlib, sys, tempfile
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

ROOT = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from recount import extract as ex, analyze as an
from recount.pdf import read_pages
from eval import score_real


def to_json(obj) -> str:
    """JSON the browser can parse: NaN and infinity become null (json.dumps would write bare NaN)."""
    def clean(o):
        if isinstance(o, float) and (o != o or o in (float("inf"), float("-inf"))):
            return None
        if isinstance(o, dict):
            return {k: clean(v) for k, v in o.items()}
        if isinstance(o, (list, tuple)):
            return [clean(v) for v in o]
        return o
    return json.dumps(clean(obj), allow_nan=False)

WEB = ROOT / "web"
SETS = {"dev": ROOT / "data" / "corpus", "holdout": ROOT / "data" / "holdout", "real": ROOT / "data" / "real",
        "real2": ROOT / "data" / "real2"}
REAL = ("real", "real2")
REPLAY = ROOT / "data" / "replay"
MAX_UPLOAD = 15 * 1024 * 1024
TYPES = {".html": "text/html; charset=utf-8", ".css": "text/css", ".js": "text/javascript",
         ".woff2": "font/woff2", ".svg": "image/svg+xml", ".png": "image/png", ".pdf": "application/pdf"}


def _load(name):
    f = REPLAY / name
    return json.loads(f.read_text(encoding="utf8")) if f.exists() else {"docs": {}, "meta": {}}


REPLAYS = {w: {"extract": _load(f"extract_{w}.json"), "pure": _load(f"pure_{w}.json")} for w in SETS}


def samples():
    out = []
    for w, folder in SETS.items():
        for m in json.loads((folder / "manifest.json").read_text(encoding="utf8")):
            out.append({"id": m["id"], "set": w, "title": m["title"], "results": m.get("results"),
                        **({"doi": m["doi"], "licence": m["licence"], "authors": m["authors"], "year": m["year"],
                            "journal": m["journal"]} if w in REAL else {})})
    return out


def _num(x):
    try:
        return round(float(str(x).strip().lstrip("=<> ").strip()), 3)
    except (TypeError, ValueError):
        return None


def judge_pure(errors, truth):
    """Mark each claim the model made on its own against the sample's answer key."""
    keyed = {}
    for t in truth:
        k = ("mean", _num(t["mean"]), int(t["n"])) if t["test"] == "grim" else ("test", _num(t["stat"]), _num(t["p_reported"]))
        keyed[k] = t
    out = []
    for e in errors:
        k = ("mean", _num(e.get("mean")), int(_num(e.get("n")) or 0)) if e.get("kind") == "mean" \
            else ("test", _num(e.get("stat")), _num(e.get("p")))
        t = keyed.get(k)
        verdict = "not_in_report" if t is None else ("right" if t["label"] != "ok" else "wrong")
        what = f"M = {e.get('mean')} (n = {e.get('n')})" if e.get("kind") == "mean" \
            else f"statistic {e.get('stat')}, p {e.get('p')}"
        out.append({"claim": what, "reason": e.get("reason", ""), "verdict": verdict})
    caught = {("mean", _num(e.get("mean")), int(_num(e.get("n")) or 0)) if e.get("kind") == "mean"
              else ("test", _num(e.get("stat")), _num(e.get("p"))) for e in errors}
    missed = sum(1 for k, t in keyed.items() if t["label"] != "ok" and k not in caught)
    return {"claims": out, "missed": missed}


def check_sample(doc_id):
    s = next((x for x in samples() if x["id"] == doc_id), None)
    if s is None:
        raise ValueError("unknown sample")
    folder = SETS[s["set"]]
    pages = read_pages(str(folder / f"{doc_id}.pdf"))
    rp = REPLAYS[s["set"]]
    raw = ex.extract_union(pages, replay=rp["extract"]["docs"].get(doc_id, []))
    res = an.analyze(raw, pages)
    if s["set"] in REAL:   # real open-access paper: hand-made key, labels recomputed with scipy
        truth = []
        for k in json.loads((folder / "key.json").read_text(encoding="utf8"))["results"]:
            if k["doc"] == doc_id:
                truth.append({"test": k["test"], "stat": float(k["stat"]), "p_reported": float(k["p"]),
                              "label": score_real.label(k)[0]})
    else:
        truth = json.loads((folder / f"{doc_id}.truth.json").read_text(encoding="utf8"))
    pure = judge_pure(rp["pure"]["docs"].get(doc_id, {}).get("errors", []), truth)
    labels = {}
    for t in truth:
        k = ("mean", _num(t["mean"]), int(t["n"])) if t["test"] == "grim" else ("test", _num(t["stat"]), _num(t["p_reported"]))
        labels[k] = t["label"]
    for r in res:   # answer key of the synthetic sample, shown so a reviewer can check each row
        k = ("mean", _num(r.get("mean")), int(r.get("n") or 0)) if r.get("kind") == "mean" \
            else ("test", _num(r.get("stat")), _num(r.get("p_reported")))
        r["answer_key"] = labels.get(k, "not_in_key")
    cover = None
    if s["set"] in REAL:   # how many of the key's checkable results were read at all
        got = [("test", _num(r.get("stat")), _num(r.get("p_reported"))) for r in res
               if r.get("kind") == "test" and r["status"] not in ("unreadable", "unverified_quote")]
        left = list(got)
        hit = 0
        for t in truth:
            k = ("test", _num(t["stat"]), _num(t["p_reported"]))
            if k in left:
                left.remove(k)
                hit += 1
        cover = {"key": len(truth), "read": hit}
    return {"source": "sample", "doc": s, "pages": pages, "results": res, "summary": an.summary(res), "cover": cover,
            "reader": f"APA rules first, then the saved output of {rp['extract']['meta'].get('model', 'the model')} "
                      "(replay) for what they missed",
            "pure": pure, "key_errors": sum(t["label"] != "ok" for t in truth), "synthetic": s["set"] not in REAL, "real": s["set"] in REAL,
            "pdf": f"samples/{s['set']}/{doc_id}.pdf"}


def check_own(pages, name):
    if os.environ.get("RECOUNT_LLM_URL"):
        try:
            raw = ex.extract_union(pages)
            reader = "APA rules first, then the language model at RECOUNT_LLM_URL for what they missed"
        except Exception as e:  # model unreachable: fall back and say so
            raw = ex.extract_rules(pages)
            reader = f"Model unreachable ({type(e).__name__}); only APA-style results were read"
    else:
        raw = ex.extract_rules(pages)
        reader = "No model connected; only APA-style results were read"
    res = an.analyze(raw, pages)
    return {"source": "upload", "doc": {"id": "own", "title": name}, "pages": pages, "results": res,
            "summary": an.summary(res), "reader": reader, "pure": None, "synthetic": False}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, code, body, ctype="application/json"):
        data = body if isinstance(body, bytes) else to_json(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        path = self.path.split("?")[0]
        if path == "/api/samples":
            return self._send(200, {"samples": samples(),
                                    "model": REPLAYS["dev"]["extract"]["meta"].get("model"),
                                    "live": bool(os.environ.get("RECOUNT_LLM_URL"))})
        if path.startswith("/samples/"):
            _, _, w, name = path.split("/", 3)
            f = (SETS.get(w, ROOT / "none") / name)
            if w in SETS and f.suffix == ".pdf" and f.resolve().parent == SETS[w].resolve() and f.exists():
                return self._send(200, f.read_bytes(), TYPES[".pdf"])
            return self._send(404, {"error": "not found"})
        f = (WEB / ("index.html" if path == "/" else path.lstrip("/"))).resolve()
        if WEB.resolve() in f.parents and f.is_file():
            return self._send(200, f.read_bytes(), TYPES.get(f.suffix, "application/octet-stream"))
        return self._send(404, {"error": "not found"})

    def do_POST(self):
        if self.path != "/api/check":
            return self._send(404, {"error": "not found"})
        n = int(self.headers.get("Content-Length") or 0)
        if n > MAX_UPLOAD:
            return self._send(413, {"error": "That file is larger than 15 MB. Try a shorter document."})
        try:
            body = json.loads(self.rfile.read(n) or b"{}")
            if body.get("sample"):
                return self._send(200, check_sample(body["sample"]))
            if body.get("text"):
                text = str(body["text"])[:200_000]
                return self._send(200, check_own([text], "Pasted text"))
            if body.get("pdf_base64"):
                data = base64.b64decode(body["pdf_base64"])
                if not data.startswith(b"%PDF"):
                    return self._send(400, {"error": "That file is not a PDF."})
                with tempfile.TemporaryDirectory() as d:
                    p = pathlib.Path(d) / "upload.pdf"
                    p.write_bytes(data)
                    pages = read_pages(str(p))
                if not any(pg.strip() for pg in pages):
                    return self._send(422, {"error": "No text found in this PDF. It may be a scan; "
                                                     "Recount does not run OCR yet."})
                return self._send(200, check_own(pages, body.get("name") or "Uploaded PDF"))
            return self._send(400, {"error": "Pick a sample, paste text or upload a PDF."})
        except ValueError as e:
            return self._send(400, {"error": str(e)})
        except Exception as e:
            return self._send(500, {"error": f"Could not read that document ({type(e).__name__})."})


def main():
    port = int(os.environ.get("PORT", "8765"))
    srv = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    print(f"Recount demo on http://127.0.0.1:{port}", flush=True)
    srv.serve_forever()


if __name__ == "__main__":
    main()
