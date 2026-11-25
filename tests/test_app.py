import json, os, pathlib, sys, threading, urllib.request
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import app


def test_featured_sample_matches_answer_key():
    r = app.check_sample("h07")
    assert r["synthetic"] is True
    flagged = [x for x in r["results"] if x["status"] in ("inconsistent", "decision_error", "grim_error")]
    # The t test is flagged. The impossible mean sits in a table that does not say the scores are
    # whole numbers, so GRIM is not run on it (since the post-hoc GRIM rule).
    assert len(flagged) == 1 and flagged[0]["kind"] == "test"
    assert all(x["answer_key"] != "ok" for x in flagged)


def test_real_paper_sample_is_labelled_real():
    r = app.check_sample("r03")
    assert r["real"] is True and r["synthetic"] is False
    assert r["doc"]["doi"] == "10.3389/fpsyg.2023.1253085" and r["doc"]["licence"] == "CC BY"
    assert any(x["answer_key"] == "ok" for x in r["results"])


def test_pure_model_claims_are_judged():
    truth = [{"test": "t", "stat": 2.0, "p_reported": 0.05, "label": "ok"},
             {"test": "grim", "mean": 3.47, "n": 25, "label": "grim_error"}]
    out = app.judge_pure([{"kind": "test", "stat": "2.00", "p": ".050"},
                          {"kind": "test", "stat": "9.99", "p": ".001"}], truth)
    assert [c["verdict"] for c in out["claims"]] == ["wrong", "not_in_report"]
    assert out["missed"] == 1


def test_own_text_without_model_uses_rules(monkeypatch):
    monkeypatch.delenv("RECOUNT_LLM_URL", raising=False)
    r = app.check_own(["We found t(28) = 2.10, p = .02 overall."], "Pasted text")
    assert r["reader"].startswith("No model connected")
    assert r["summary"]["flagged"] == 1


def test_http_endpoints():
    srv = app.ThreadingHTTPServer(("127.0.0.1", 0), app.Handler)
    port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        base = f"http://127.0.0.1:{port}"
        s = json.load(urllib.request.urlopen(base + "/api/samples"))
        assert len(s["samples"]) == 32   # 10 dev, 8 holdout, 8 real, 6 real2
        req = urllib.request.Request(base + "/api/check", data=json.dumps({"pdf_base64": "aGVsbG8="}).encode(),
                                     headers={"Content-Type": "application/json"})
        try:
            urllib.request.urlopen(req)
            assert False, "non-PDF upload must be refused"
        except urllib.error.HTTPError as e:
            assert e.code == 400
        try:
            urllib.request.urlopen(base + "/../app.py")
            assert False
        except urllib.error.HTTPError as e:
            assert e.code == 404
    finally:
        srv.shutdown()


def test_json_for_the_browser_has_no_nan():
    s = app.to_json({"p": float("nan"), "rows": [float("inf"), 1.5]})
    assert "NaN" not in s and "Infinity" not in s and json.loads(s) == {"p": None, "rows": [None, 1.5]}
