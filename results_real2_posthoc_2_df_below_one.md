### real2: 6 open-access papers (CC BY), 152 checkable results, 16 real inconsistencies

> POST-HOC, AFTER THE ONE SCORED RUN: the rules and the model's copies read p in scientific notation (since f7cc085), and a test whose copied df is below 1 is left unchecked instead of giving p = NaN (found on paper s05 when the static demo failed to load). Same saved model output, scored again; the scored run stays in results_real2.json. Code at commit `d2ac553`.

| System | Read and checked | Missed | Real errors flagged | False alarms |
|---|---|---|---|---|
| Recount: model copies numbers, code recomputes | 56/152 | 96 | 6/16 | 16 |
| APA-only regex + same checker (statcheck-like) | 65/152 | 87 | 8/16 | 14 |
| Union: regex first, model reads only what the regex missed | 94/152 | 58 | 10/16 | 17 |
| Same model asked to find the errors itself | n/a | n/a | 0/16 | 8 |

Per paper (Recount: model copies numbers, code recomputes):

| Paper | DOI | Licence | Results in key | Read and checked | Missed | Real errors | Errors flagged | False alarms | Other items read |
|---|---|---|---|---|---|---|---|---|---|
| s01 | 10.3389/fpsyg.2024.1411747 | CC BY | 25 | 17 | 8 | 2 | 0 | 0 | 0 |
| s02 | 10.3389/fpsyg.2024.1412131 | CC BY | 40 | 10 | 30 | 9 | 4 | 2 | 201 |
| s03 | 10.1371/journal.pone.0296755 | CC BY 4.0 | 26 | 15 | 11 | 2 | 1 | 13 | 36 |
| s04 | 10.1371/journal.pone.0302023 | CC BY 4.0 | 16 | 5 | 11 | 0 | 0 | 0 | 5 |
| s05 | 10.1371/journal.pone.0291979 | CC BY 4.0 | 16 | 9 | 7 | 3 | 1 | 1 | 21 |
| s06 | 10.1371/journal.pone.0296520 | CC BY 4.0 | 29 | 0 | 29 | 0 | 0 | 0 | 0 |
| **Total** | | | **152** | **56** | **96** | **16** | **6** | **16** | **263** |

Per paper (APA-only regex + same checker (statcheck-like)):

| Paper | DOI | Licence | Results in key | Read and checked | Missed | Real errors | Errors flagged | False alarms | Other items read |
|---|---|---|---|---|---|---|---|---|---|
| s01 | 10.3389/fpsyg.2024.1411747 | CC BY | 25 | 3 | 22 | 2 | 0 | 0 | 0 |
| s02 | 10.3389/fpsyg.2024.1412131 | CC BY | 40 | 19 | 21 | 9 | 7 | 2 | 2 |
| s03 | 10.1371/journal.pone.0296755 | CC BY 4.0 | 26 | 20 | 6 | 2 | 1 | 12 | 10 |
| s04 | 10.1371/journal.pone.0302023 | CC BY 4.0 | 16 | 15 | 1 | 0 | 0 | 0 | 0 |
| s05 | 10.1371/journal.pone.0291979 | CC BY 4.0 | 16 | 0 | 16 | 3 | 0 | 0 | 0 |
| s06 | 10.1371/journal.pone.0296520 | CC BY 4.0 | 29 | 8 | 21 | 0 | 0 | 0 | 0 |
| **Total** | | | **152** | **65** | **87** | **16** | **8** | **14** | **12** |

Per paper (Union: regex first, model reads only what the regex missed):

| Paper | DOI | Licence | Results in key | Read and checked | Missed | Real errors | Errors flagged | False alarms | Other items read |
|---|---|---|---|---|---|---|---|---|---|
| s01 | 10.3389/fpsyg.2024.1411747 | CC BY | 25 | 17 | 8 | 2 | 0 | 0 | 0 |
| s02 | 10.3389/fpsyg.2024.1412131 | CC BY | 40 | 19 | 21 | 9 | 7 | 3 | 202 |
| s03 | 10.1371/journal.pone.0296755 | CC BY 4.0 | 26 | 26 | 0 | 2 | 2 | 13 | 36 |
| s04 | 10.1371/journal.pone.0302023 | CC BY 4.0 | 16 | 15 | 1 | 0 | 0 | 0 | 5 |
| s05 | 10.1371/journal.pone.0291979 | CC BY 4.0 | 16 | 9 | 7 | 3 | 1 | 1 | 21 |
| s06 | 10.1371/journal.pone.0296520 | CC BY 4.0 | 29 | 8 | 21 | 0 | 0 | 0 | 0 |
| **Total** | | | **152** | **94** | **58** | **16** | **10** | **17** | **264** |
