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
STILLS = HERE / "work" / "stills"
WORK = HERE / "work" / "seg"
OUT = HERE / "recount_demo.mp4"
KDIR = pathlib.Path(os.environ.get("KOKORO_DIR", "E:/_tmp_claude/kokoro_model"))
FONT = ImageFont.truetype("C:/Windows/Fonts/seguisb.ttf", 36)
GAP = 0.35
W, H, BAND = 1920, 1080, 120

# (still, subtitle, what the voice says)
SCRIPT = [
    ("02_h07_row", "This synthetic report says t(38) = 2.58, p = .006. Recomputed, that p is .014.",
     "This synthetic report says t, thirty-eight, equals 2.58, p equals point zero zero six. Recomputed, that p is point zero one four."),
    ("01_h07", "Recount also found a mean that is impossible with 20 people.",
     "Recount also found a mean that is impossible with twenty people."),
    ("03_h07_side", "We asked the same model to find the errors by itself.",
     "We asked the same model to find the errors by itself."),
    ("03_h07_side", "It called a correct mean impossible, and missed both real errors.",
     "It called a correct mean impossible, and missed both real errors."),
    ("card_problem", "In eight psychology journals, about half of the papers with significance tests had a p-value that did not match its own numbers.",
     "In eight psychology journals, about half of the papers with significance tests had a p-value that did not match its own numbers."),
    ("card_how", "In Recount, a small open model only copies the numbers out of each sentence or table row.",
     "In Recount, a small open model only copies the numbers out of each sentence or table row."),
    ("card_how", "Code checks that every number is really in the text, then recomputes each p-value.",
     "Code checks that every number is really in the text, then recomputes each p-value."),
    ("06_h07_detail", "Click a row to see the arithmetic, including the range allowed by rounding.",
     "Click a row to see the arithmetic, including the range allowed by rounding."),
    ("card_results", "On a held-out set, run once, Recount caught 12 of 14 planted errors, with one false alarm.",
     "On a held-out set, run once, Recount caught twelve of fourteen planted errors, with one false alarm."),
    ("card_results", "The same model on its own caught 4, with 7 false alarms.",
     "The same model on its own caught four, with seven false alarms."),
    ("08_h04_fail", "It still makes mistakes. Here the model read a correlation as a t test.",
     "It still makes mistakes. Here the model read a correlation as a t test."),
    ("08_h04_fail", "The page shows what it read, so you can catch it.",
     "The page shows what it read, so you can catch it."),
    ("09_h08_clean", "On a report with no planted errors, there is nothing to fix.",
     "On a report with no planted errors, there is nothing to fix."),
    ("11_own_form", "To check your own report, upload a PDF or paste text. Here, a real open-access paper.",
     "To check your own report, upload a PDF or paste text. Here, a real open-access paper."),
    ("12_own_pdf", "With the local model on, this paper took about 15 seconds. 13 of the 14 checked results add up.",
     "With the local model on, this paper took about fifteen seconds. Thirteen of the fourteen checked results add up."),
    ("12b_own_pdf_flag", "The one flagged is a false alarm: a regression coefficient and its standard error were read as a t test.",
     "The one flagged is a false alarm. A regression coefficient and its standard error were read as a t test."),
    ("13_own_paste", "Text you paste, in any wording, works too. Here the t test does not add up.",
     "Text you paste, in any wording, works too. Here, the t test does not add up."),
    ("card_holdout2", "A second held-out set, made by a different script, was harder. In its one scored run, 9 of 13 errors were caught, with 6 false alarms.",
     "A second held-out set, made by a different script, was harder. In its one scored run, nine of thirteen errors were caught, with six false alarms."),
    ("card_holdout2", "Three of the misses used the Unicode minus sign. It was fixed after scoring, so this result is post-hoc: 12 of 13, still with 6 false alarms.",
     "Three of the misses used the Unicode minus sign. It was fixed after scoring, so this result is post-hoc. Twelve of thirteen, still with six false alarms."),
    ("card_real", "In its one scored run on 8 real open-access papers, Recount read 47 of 77 results and missed the one real error.",
     "In its one scored run on eight real open-access papers, Recount read forty-seven of seventy-seven results, and missed the one real error."),
    ("card_real", "A plain regular expression caught it. Real papers are where Recount still needs work.",
     "A plain regular expression caught it. Real papers are where Recount still needs work."),
    ("14_real_r02", "Here the model read a regression table as chi-square tests. Those are false alarms.",
     "Here, the model read a regression table as chi-square tests. Those are false alarms."),
    ("card_end", "Recount is open source and runs on your own computer.",
     "Recount is open source, and runs on your own computer."),
]


def wrap(draw, text, width):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if draw.textlength(t, font=FONT) > width and cur:
            lines.append(cur)
            cur = w
        else:
            cur = t
    return lines + [cur]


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
