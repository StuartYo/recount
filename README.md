# Recount

Recount reads a paper or report, finds every reported test result and mean, and recomputes them. When the numbers an author wrote do not agree with each other, it marks the sentence or table row, says by how much, and says who read it: fixed APA rules or a small language model.

Test documents in this repository are of two kinds. **Synthetic** reports are invented, with errors planted on purpose and an answer key. **Real** papers are 14 open-access articles released under CC BY (`data/real/`, `data/real2/`; DOIs and licences in each `SOURCES.md`).

## The problem

Nuijten and colleagues checked about 258,000 p-values from eight psychology journals. Roughly half of the papers that used significance tests had at least one p-value that did not match its own test statistic and degrees of freedom, and about one paper in eight had an error large enough to change a conclusion ([Behavior Research Methods, 2016](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC5101263/)).

statcheck, an R package from the same group, already finds these errors when a result is written in one fixed APA form in plain text (`t(28) = 2.10, p = .045`). A result with an effect size between the statistic and p, a result in a table, or a PDF whose text lost its spaces is skipped. Recount is my attempt at that gap.

## How it works

1. **Code** splits each page into sentences and table rows. A table row keeps its caption and column headers.
2. **APA rules** (a regular expression for the standard form) read what they can.
3. **A language model** reads only the snippets the rules did not, and copies the numbers into JSON: test, statistic, degrees of freedom, p as printed, or a mean with its sample size. It is told never to compute anything.
4. **Code** checks that every number the model returned appears in that snippet as a whole token and that the named test is printed there. Anything else is dropped as "not trusted".
5. **Code** recomputes each p-value with scipy, allowing for the rounding of the printed numbers, and runs the GRIM test on means of whole-number scores (Brown and Heathers, 2017: with n whole-number ratings, the mean must be a multiple of 1/n).
6. The page lists every mismatch with the original text, the reported and recomputed p on a small 0 to .10 scale, and whether the error moves the result across p = .05.

The model never does arithmetic. When a table caption says "df = 2n − 2", the model copies n and the rule, and code computes df.

## Where AI is used

Model: Qwen2.5-3B-Instruct (Q4_K_M GGUF, open weights) running locally through llama.cpp's `llama-server`, temperature 0. No paid service.

Example (synthetic report). Input snippet:
`The interaction was reliable (r = .36, df = 48, p = .010); a simple-effects test at the high level gave a t statistic of 2.58 on 38 degrees of freedom (p = .006)`

Model output:
`{"items": [{"kind":"test","test":"r","stat":".36","df1":"48","p":"= .010"}, {"kind":"test","test":"t","stat":"2.58","df1":"38","p":"= .006"}]}`

Code then finds that t(38) = 2.58 gives p = .0139 (between .0137 and .0140 given rounding), so the reported .006 does not add up.

Example (real paper S05, Lee and Kim 2024, PLOS ONE, CC BY 4.0). The PDF text reads `F(1,69)=16.96,η 2=0.20,p<.0001`: no spaces, effect size in the middle. The APA rules read none of the 16 results in this paper. The model copied this one as `"test":"F","stat":"16.96","df1":"1","df2":"69","p":"< .0001"` (it also returned an `n` and a df rule, which code ignores because df is printed); scipy gives p = .000104, which is not below .0001. A small error that does not change the conclusion, and one the rules could not see.

## Test results

Each set was committed before its one scored run. The scored numbers stay as they were; changes made afterwards are scored again on the same saved model output and kept in separate files marked post-hoc.

### Real papers, second set (the cleanest test)

6 papers (2 Frontiers in Psychology, 4 PLOS ONE, 2024, CC BY), 152 results printed with statistic, df and p, 16 real inconsistencies. The papers were picked by a fixed search and rule (written in `data/real2/SOURCES.md`), the answer key was typed and committed (git tag `real2-freeze`) before any system saw them, and each system was run once with the code at `f625832`.

| System | Read and checked | Missed | Real errors flagged | False alarms |
|---|---|---|---|---|
| **Recount: APA rules first, model for the rest** | **79/152** | **73** | **5/16** | **32** |
| Model reading alone, same checker | 51/152 | 101 | 4/16 | 17 |
| APA rules alone (statcheck-like regex), same checker | 50/152 | 102 | 3/16 | 28 |
| Same model asked to find the errors itself | n/a | n/a | 0/16 | 8 |

Recount read more results and flagged more real errors than either part alone. False alarms are the weak point: 15 come from p-values in scientific notation (`p = 2.87e-9` read as `p = 2.87`) in S02, and 13 from one-sided tests in S03 that the rows themselves do not label. Full tables per paper: [`results_real2.md`](results_real2.md).

### Synthetic sets

Scored before the APA rules were put in front of the model, so "Recount" here is the model reading alone with the same checker.

| Set, scored once | Recount: caught, false alarms | APA rules alone | Model finding errors itself |
|---|---|---|---|
| dev: 10 reports, 20 planted errors (used while building) | 20/20, 0 | 4/20, 0 | 1/20, 21 |
| holdout: 8 reports, 14 planted errors, new seed and sentence shapes | 12/14, 1 | 3/14, 0 | 4/14, 7 |
| holdout2: 8 two-column reports, 13 errors, separate generator and wording from real papers | 9/13, 6 | 2/13, 1 | 0/13, 15 |

One change after the first freeze: 5 lines were added to `eval/run_eval.py` so that the answer-key row ("Checker alone") passes the table's df rule the same way the model does. Recount's code was not changed for it. Full tables: [`results.md`](results.md) (dev, holdout and holdout2 frozen runs; the "Checker alone" upper-bound row is the one exception noted above). Running the model over the 8 holdout reports took 58 seconds on a laptop GPU (RTX 4050, 6 GB).

### Real papers, first set

8 papers (6 Frontiers in Psychology, 2 PLOS ONE, CC BY), 77 results, 1 real inconsistency (r07: F(1, 38) = 11.98 gives p = .0013, printed p < .001). Key committed before the run (`6a08402`), run once at `01fed32`, before the rules were put in front:

| System | Read and checked | Real error flagged | False alarms |
|---|---|---|---|
| Recount, model reading alone | 47/77 | 0/1 | 9 |
| APA rules alone | 44/77 | 1/1 | 0 |
| Same model asked to find the errors itself | n/a | 0/1 | 12 |

Recount lost to the regex here, and this run is what led to most of the post-hoc fixes: table rows built from separated lines were rejected, PLOS PDFs lose their spaces, regression tables were read as tests with df taken from the SE column, and means were checked with n taken from an SD.

### Post-hoc: the current code on the same saved model output

Made after I had seen the errors above, so these are not a fresh test. Fixes, in order: the Unicode minus sign (`2a65b65`); sentences that run around a table (`2d59611`); copied numbers must be whole tokens, the named test must be printed, coefficient and correlation table rows are not tested, GRIM only for whole-number scores, and the union mode itself (`7fcc751`); p in scientific notation (`f7cc085`); a test whose copied df is below 1 is left unchecked instead of giving p = NaN (`d2ac553`).

| Set | Recount now | APA rules alone now |
|---|---|---|
| Real, second set: read, real errors flagged, false alarms | 94/152, 10/16, 17 | 65/152, 8/16, 14 |
| Real, first set | 68/77, 1/1, 1 | 44/77, 1/1, 0 |
| holdout2: caught, false alarms | 12/13, 2 | 4/13, 1 |
| holdout: caught, false alarms | 10/14, 0 | 3/14, 0 |
| dev | 20/20, 0 | 4/20, 0 |

The holdout went down from 12/14 to 10/14. Three planted impossible means sit in tables that never say the scores are whole numbers, so GRIM is no longer run on them (the answer-key row drops to 11/14 for the same reason). I kept the rule because on real papers GRIM on non-integer scores gave only false alarms. Files: [`results_posthoc_5_df_below_one.md`](results_posthoc_5_df_below_one.md), [`results_real2_posthoc_2_df_below_one.md`](results_real2_posthoc_2_df_below_one.md); the earlier `results_posthoc_*` files show each step.

### Not compared with statcheck

Recount was not run against statcheck itself (it needs an R installation). The "APA rules alone" rows use my own regular expression for the standard form, fed into the same checker, so that every system differs only in how it reads.

### Failure cases

- **Relation copied wrong (false alarm, S05).** The model copied `F(1,69)=11.42, p=.001` as `p < .001`. The page shows "Model copied it as F(1, 69) = 11.42, p < .001" under the quote so a reader can catch it.
- **Scientific notation (false alarms, S02).** `p = 2.87e-9` was cut to `p = 2.87`, which turned correct results into false decision errors. Fixed after scoring.
- **One-sided tests (false alarms, S03).** Rows from tests the text calls one-tailed are checked two-sided. Not fixed.
- **Text without spaces (PLOS).** pdfplumber drops the spaces, so sentences cannot be cut and the model gets a whole page as one snippet; it sometimes copies an effect size as df. One such copy (d = 0.65 as df 0) gave p = NaN and stopped the hosted demo page for S05 from loading; it is now left unchecked.
- **Synthetic holdout.** The model copied `r(28) = .37, p = .044` as a t test (false alarm), skipped the mean in a table row (missed impossible mean), and dropped a caption's df rule (missed p error).

## Known limits

- Scanned PDFs are not supported (no OCR). The page says so when a PDF has no text.
- Only t, F, χ², z and r with two-sided p-values. One-sided tests reported without saying so in the same sentence are flagged.
- On new real papers Recount read about half of the printed results in its scored run (6 in 10 with the post-hoc fixes). The model sometimes borrows df or n from a neighbouring number; two-column pages can mix up results; decimal df (Welch) are cut to whole numbers.
- It checks that numbers agree with each other. It cannot tell whether the study design or the choice of test is right.

## Run it

Python 3.11+.

```
pip install -r requirements.txt
python app.py               # http://127.0.0.1:8765
```

The sample reports and the 14 real papers use the saved model output in `data/replay/`, so the demo needs no model and no key. Click a row to see the model's output for that snippet and the recomputation. Your own PDF or pasted text is read with the APA rules only, unless a model is connected:

```
llama-server -m qwen2.5-3b-instruct-q4_k_m.gguf --port 8091 -ngl 99
set RECOUNT_LLM_URL=http://127.0.0.1:8091/v1/chat/completions      (Windows; export on macOS/Linux)
python app.py
```

Any OpenAI-compatible endpoint works (`RECOUNT_LLM_URL`, optional `RECOUNT_LLM_KEY`, `RECOUNT_LLM_MODEL`). A static copy for any static host (saved runs only, no server code): `python tools/build_static.py` writes `dist/`.

Reproduce the numbers:

```
python -m pytest                              # all tests
python eval/run_eval.py --out results_check   # synthetic sets and real set 1 with the current code
python eval/score_real.py --which real2       # real set 2, every flag and miss, row by row
python eval/record.py holdout                 # re-run the model (needs RECOUNT_LLM_URL); also dev, holdout2, real, real2
```

`results.json` / `results.md` hold the frozen first-run scores and the script will not overwrite them.

## What was built during the event, and AI assistance

Everything in this repository was written during the AI OpenBuild window (from November 2026). Existing components: scipy, pdfplumber, PyMuPDF (only to draw the synthetic PDFs), llama.cpp, the Qwen2.5-3B-Instruct weights, IBM Plex fonts and Noto Serif (SIL Open Font License). The 14 real papers belong to their authors and are redistributed under CC BY (`data/real/SOURCES.md`, `data/real2/SOURCES.md`).

Licences of the parts that are not mine: Qwen2.5-3B-Instruct is released under the Qwen Research License (non-commercial, research and evaluation only; checked on its Hugging Face model card, 2026-11-24). The weights are not included in this repository; you download them yourself. "Qwen is licensed under the Qwen RESEARCH LICENSE AGREEMENT, Copyright (c) Alibaba Cloud. All Rights Reserved." The demo video narration uses Kokoro-82M (Apache-2.0) through kokoro-onnx (MIT).

AI assistance: Claude (Anthropic) was used as a coding assistant to draft code, tests and this README, and to help type the real-paper answer keys; each key entry carries its excerpt so it can be checked against the PDF. I chose the problem, the design (the model copies, code computes), the evaluation and the rule that each set is committed before its one scored run, and checked the results. The language model inside the product is Qwen2.5-3B-Instruct, as described above.

## Licence

MIT. See [LICENSE](LICENSE).
