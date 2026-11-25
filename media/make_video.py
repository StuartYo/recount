"""Build the demo video from still frames + Kokoro narration + burned-in English subtitles.

  node tools/video_shots.js media/work/stills      (app must be running: python app.py)
  python media/make_video.py                        -> media/recount_demo.mp4

Kokoro model files are read from KOKORO_DIR (default E:/_tmp_claude/kokoro_model).
"""
import json, os, pathlib, subprocess, wave
import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw, ImageFont
from kokoro_onnx import Kokoro

HERE = pathlib.Path(__file__).resolve().parent
STILLS = HERE / "work" / "stills_v8"
WORK = HERE / "work" / "seg"
OUT = HERE / "recount_demo.mp4"
KDIR = pathlib.Path(os.environ.get("KOKORO_DIR", "E:/_tmp_claude/kokoro_model"))
FONT = ImageFont.truetype("C:/Windows/Fonts/seguisb.ttf", 36)
GAP = 0.35
W, H, BAND = 1920, 1080, 120

# (still, subtitle, what the voice says)
SCRIPT = [
    ("card_problem", "In eight psychology journals, about half of the papers with significance tests had a p-value that did not match its own numbers.",
     "In eight psychology journals, about half of the papers with significance tests had a p-value that did not match its own numbers."),
    ("card_problem", "About one in eight had an error big enough to change a conclusion.",
     "About one in eight had an error big enough to change a conclusion."),
    ("04_win_s05_bar", "Recount recomputes every statistic in a paper. In this real open-access paper, the standard APA pattern read none of the results.",
     "Recount recomputes every statistic in a paper. In this real open-access paper, the standard A.P.A. pattern read none of the results."),
    ("04_win_s05_bar", "The PDF text lost its spaces. A small open model copied the numbers instead: 9 results.",
     "The PDF text lost its spaces. A small open model copied the numbers instead. Nine results."),
    ("05_win_s05", "Here F(1, 69) = 16.96 gives p = .0001, not below .0001 as printed.",
     "Here, F, one and sixty-nine, equals 16.96. That gives p equals point zero zero zero one, not below point zero zero zero one, as printed."),
    ("05_win_s05", "A small error that does not change the conclusion, but one the rules could not see.",
     "A small error that does not change the conclusion, but one the rules could not see."),
    ("card_how", "The model never computes. APA rules read first, the model copies what they miss, and code recomputes each p-value.",
     "The model never computes. A P A rules read first, the model copies what they miss, and code recomputes each p-value."),
    ("card_how", "Code also drops any number the model copied that is not really in the text.",
     "Code also drops any number the model copied that is not really in the text."),
    ("06_h07_detail", "You can click a row to see what the model copied and the arithmetic, with the range allowed by rounding.",
     "You can click a row to see what the model copied, and the arithmetic, with the range allowed by rounding."),
    ("03_h07_side", "On this synthetic report, Recount caught the planted error. The same model, asked to find errors itself, caught none.",
     "On this synthetic report, Recount caught the planted error. The same model, asked to find errors itself, caught none."),
    ("card_real", "On six new real papers, with the answer key committed before one run, Recount read 79 of 152 results and flagged 5 of 16 real errors.",
     "On six new real papers, with the answer key committed before one run, Recount read seventy-nine of a hundred and fifty-two results, and flagged five of sixteen real errors."),
    ("card_real", "The APA rules alone read 50 and flagged 3. But Recount also raised 32 false alarms.",
     "The A P A rules alone read fifty, and flagged three. But Recount also raised thirty-two false alarms."),
    ("16_fail_s03", "Most came from p-values in scientific notation, and from one-sided tests like this one, checked as two-sided.",
     "Most came from p-values in scientific notation, and from one-sided tests like this one, checked as two-sided."),
    ("card_real", "Fixes made after that run are scored again on the same saved output and kept apart: 17 false alarms.",
     "Fixes made after that run are scored again on the same saved output, and kept apart. Seventeen false alarms."),
    ("card_synth", "On synthetic held-out sets, each scored once, Recount caught 12 of 14 planted errors, and 9 of 13 on a harder set.",
     "On synthetic held-out sets, each scored once, Recount caught twelve of fourteen planted errors, and nine of thirteen on a harder set."),
    ("11_own_form", "To check your own paper, run Recount on your computer and upload a PDF.",
     "To check your own paper, run Recount on your computer, and upload a PDF."),
    ("12_own_pdf", "With the local model on a laptop GPU, this paper took about two minutes. All 13 checked results add up.",
     "With the local model on a laptop GPU, this paper took about two minutes. All thirteen checked results add up."),
    ("card_end", "Recount is open source and runs on your own computer.",
     "Recount is open source, and runs on your own computer."),
]


def wrap(draw, text, width):
    """One line if it fits; otherwise two lines split where the longer line is shortest (no lone last word)."""
    if draw.textlength(text, font=FONT) <= width:
        return [text]
    words = text.split()
    best = None
    for i in range(1, len(words)):
        a, b = " ".join(words[:i]), " ".join(words[i:])
        m = max(draw.textlength(a, font=FONT), draw.textlength(b, font=FONT))
        if m <= width and (best is None or m < best[0]):
            best = (m, [a, b])
    return best[1] if best else [text, "", ""]


def frame(still, sub, path):
    img = Image.new("RGB", (W, H), "#1B1F2A")
    shot = Image.open(STILLS / f"{still}.png").convert("RGB").resize((W, H - BAND), Image.LANCZOS)
    img.paste(shot, (0, 0))
    d = ImageDraw.Draw(img)
    lines = wrap(d, sub, W - 240)
    if len(lines) > 2:
        raise SystemExit(f"subtitle too long: {sub}")
    lh = 46
    y0 = H - BAND + (BAND - lh * len(lines)) // 2 - 4
    for i, ln in enumerate(lines):
        tw = d.textlength(ln, font=FONT)
        d.text(((W - tw) / 2, y0 + i * lh), ln, font=FONT, fill="#F4F2EC")
    img.save(path)


def main():
    WORK.mkdir(parents=True, exist_ok=True)
    k = Kokoro(str(KDIR / "kokoro-v1.0.onnx"), str(KDIR / "voices-v1.0.bin"))
    audio, sr, concat, timeline, t = [], None, [], [], 0.0
    for i, (still, sub, say) in enumerate(SCRIPT):
        samples, sr = k.create(say, voice="am_michael", speed=1.15, lang="en-us")
        samples = np.concatenate([samples, np.zeros(int(GAP * sr), dtype=samples.dtype)])
        if i == 0:
            samples = np.concatenate([np.zeros(int(0.4 * sr), dtype=samples.dtype), samples])
        dur = len(samples) / sr
        audio.append(samples)
        fp = WORK / f"f{i:02d}.png"
        frame(still, sub, fp)
        concat.append(f"file '{fp.as_posix()}'\nduration {dur:.3f}")
        timeline.append({"i": i, "still": still, "start": round(t, 2), "end": round(t + dur, 2), "sub": sub, "say": say})
        t += dur
    tail = 1.5
    audio.append(np.zeros(int(tail * sr), dtype=audio[0].dtype))
    concat.append(f"file '{(WORK / f'f{len(SCRIPT) - 1:02d}.png').as_posix()}'\nduration {tail:.3f}")
    concat.append(f"file '{(WORK / f'f{len(SCRIPT) - 1:02d}.png').as_posix()}'")
    sf.write(WORK / "voice.wav", np.concatenate(audio), sr)
    (WORK / "list.txt").write_text("\n".join(concat) + "\n", encoding="utf8")
    (HERE / "timeline.json").write_text(json.dumps(timeline, indent=1), encoding="utf8")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(WORK / "list.txt"),
                    "-i", str(WORK / "voice.wav"), "-vf", "fps=30,format=yuv420p", "-c:v", "libx264",
                    "-preset", "slow", "-crf", "26", "-tune", "stillimage", "-c:a", "aac", "-b:a", "96k",
                    "-shortest", "-movflags", "+faststart", str(OUT)], check=True)
    print(f"{OUT} {t + tail:.1f}s {OUT.stat().st_size / 1e6:.2f} MB")


if __name__ == "__main__":
    main()
