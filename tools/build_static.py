"""Build a static copy of the demo (saved sample runs only) into dist/ for any static host.

  python tools/build_static.py
"""
import json, pathlib, shutil, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import app

DIST = ROOT / "dist"
if DIST.exists():
    shutil.rmtree(DIST)
shutil.copytree(ROOT / "web", DIST)
html = (DIST / "index.html").read_text(encoding="utf8")
(DIST / "index.html").write_text(html.replace('<html lang="en">', '<html lang="en" data-static="1">'), encoding="utf8")
(DIST / "api" / "check").mkdir(parents=True)
samples = app.samples()
(DIST / "api" / "samples.json").write_text(json.dumps({"samples": samples}), encoding="utf8")
for s in samples:
    (DIST / "api" / "check" / f"{s['id']}.json").write_text(app.to_json(app.check_sample(s["id"])), encoding="utf8")
    d = DIST / "samples" / s["set"]
    d.mkdir(parents=True, exist_ok=True)
    shutil.copy(app.SETS[s["set"]] / f"{s['id']}.pdf", d)
print(f"{DIST}: {len(samples)} samples")
