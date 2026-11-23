> **POST-HOC FIX, AFTER THE HOLDOUT WAS SCORED. Same saved model outputs as the frozen run (data/replay), scored with code changed after that run. The frozen scores stay in results.json and results.md and are not replaced by these.**
>
> Fix: after seeing the errors on r01-r08 and the synthetic sets: copied numbers must be whole tokens; the named test must be printed; coefficient and correlation table rows are not tested; GRIM only for whole-number scores; new union mode (regex first, the model reads only what the regex missed). Code at commit `7fcc751`.

### dev set: 10 synthetic reports, 80 results, 20 injected errors

| System | Precision | Recall | Errors caught | False alarms | Decision errors caught |
|---|---|---|---|---|---|
| Checker alone, perfect extraction (upper bound) | 1.00 | 1.00 | 20/20 | 0 | 7/7 |
| Recount: model copies numbers, code recomputes | 1.00 | 1.00 | 20/20 | 0 | 7/7 |
| APA-only regex + same checker (statcheck-like) | 1.00 | 0.20 | 4/20 | 0 | 4/7 |
| Same model asked to find the errors itself | 0.04 | 0.05 | 1/20 | 21 | 0/7 |
| Union: regex first, model reads only what the regex missed | 1.00 | 1.00 | 20/20 | 0 | 7/7 |

### holdout set: 8 synthetic reports, 77 results, 14 injected errors

| System | Precision | Recall | Errors caught | False alarms | Decision errors caught |
|---|---|---|---|---|---|
| Checker alone, perfect extraction (upper bound) | 1.00 | 0.79 | 11/14 | 0 | 4/4 |
| Recount: model copies numbers, code recomputes | 1.00 | 0.71 | 10/14 | 0 | 4/4 |
| APA-only regex + same checker (statcheck-like) | 1.00 | 0.21 | 3/14 | 0 | 2/4 |
| Same model asked to find the errors itself | 0.36 | 0.29 | 4/14 | 7 | 1/4 |
| Union: regex first, model reads only what the regex missed | 1.00 | 0.71 | 10/14 | 0 | 4/4 |

### holdout2 set: 8 synthetic reports, 64 results, 13 injected errors

| System | Precision | Recall | Errors caught | False alarms | Decision errors caught |
|---|---|---|---|---|---|
| Checker alone, perfect extraction (upper bound) | 1.00 | 0.92 | 12/13 | 0 | 6/7 |
| Recount: model copies numbers, code recomputes | 0.75 | 0.92 | 12/13 | 4 | 6/7 |
| APA-only regex + same checker (statcheck-like) | 0.80 | 0.31 | 4/13 | 1 | 1/7 |
| Same model asked to find the errors itself | 0.00 | 0.00 | 0/13 | 15 | 0/7 |
| Union: regex first, model reads only what the regex missed | 0.86 | 0.92 | 12/13 | 2 | 6/7 |

### real papers: 8 open-access articles (CC BY), 77 checkable results, 1 real inconsistency

| System | Read and checked | Missed | Real errors flagged | False alarms |
|---|---|---|---|---|
| Recount: model copies numbers, code recomputes | 61/77 | 16 | 0/1 | 1 |
| APA-only regex + same checker (statcheck-like) | 44/77 | 33 | 1/1 | 0 |
| Union: regex first, model reads only what the regex missed | 68/77 | 9 | 1/1 | 1 |
| Same model asked to find the errors itself | n/a | n/a | 0/1 | 12 |

Per paper (Recount):

| Paper | DOI | Licence | Results in key | Read and checked | Missed | Real errors | Errors flagged | False alarms | Other items read |
|---|---|---|---|---|---|---|---|---|---|
| r01 | 10.3389/fpsyg.2023.1281255 | CC BY | 16 | 12 | 4 | 0 | 0 | 0 | 0 |
| r02 | 10.3389/fpsyg.2023.1321552 | CC BY | 9 | 7 | 2 | 0 | 0 | 0 | 0 |
| r03 | 10.3389/fpsyg.2023.1253085 | CC BY | 14 | 13 | 1 | 0 | 0 | 0 | 0 |
| r04 | 10.3389/fpsyg.2023.1190620 | CC BY | 14 | 11 | 3 | 0 | 0 | 0 | 0 |
| r05 | 10.3389/fpsyg.2023.1284739 | CC BY | 3 | 3 | 0 | 0 | 0 | 0 | 2 |
| r06 | 10.3389/fpsyg.2023.1265284 | CC BY | 9 | 8 | 1 | 0 | 0 | 0 | 4 |
| r07 | 10.1371/journal.pone.0285972 | CC BY 4.0 | 7 | 3 | 4 | 1 | 0 | 0 | 5 |
| r08 | 10.1371/journal.pone.0240784 | CC BY 4.0 | 5 | 4 | 1 | 0 | 0 | 1 | 4 |
| **Total** | | | **77** | **61** | **16** | **1** | **0** | **1** | **15** |
