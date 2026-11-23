### real2: 6 open-access papers (CC BY), 152 checkable results, 16 real inconsistencies

> One scored run. The answer key was committed (git tag real2-freeze) before any system was run on these papers; the code was committed before this run and not changed for it. Code at commit `f625832`.

| System | Read and checked | Missed | Real errors flagged | False alarms |
|---|---|---|---|---|
| Recount: model copies numbers, code recomputes | 51/152 | 101 | 4/16 | 17 |
| APA-only regex + same checker (statcheck-like) | 50/152 | 102 | 3/16 | 28 |
| Union: regex first, model reads only what the regex missed | 79/152 | 73 | 5/16 | 32 |
| Same model asked to find the errors itself | n/a | n/a | 0/16 | 8 |

Per paper (Recount: model copies numbers, code recomputes):

| Paper | DOI | Licence | Results in key | Read and checked | Missed | Real errors | Errors flagged | False alarms | Other items read |
|---|---|---|---|---|---|---|---|---|---|
| s01 | 10.3389/fpsyg.2024.1411747 | CC BY | 25 | 17 | 8 | 2 | 0 | 0 | 0 |
| s02 | 10.3389/fpsyg.2024.1412131 | CC BY | 40 | 5 | 35 | 9 | 2 | 2 | 196 |
| s03 | 10.1371/journal.pone.0296755 | CC BY 4.0 | 26 | 15 | 11 | 2 | 1 | 13 | 36 |
| s04 | 10.1371/journal.pone.0302023 | CC BY 4.0 | 16 | 5 | 11 | 0 | 0 | 0 | 5 |
| s05 | 10.1371/journal.pone.0291979 | CC BY 4.0 | 16 | 9 | 7 | 3 | 1 | 2 | 21 |
| s06 | 10.1371/journal.pone.0296520 | CC BY 4.0 | 29 | 0 | 29 | 0 | 0 | 0 | 0 |
| **Total** | | | **152** | **51** | **101** | **16** | **4** | **17** | **258** |

Per paper (APA-only regex + same checker (statcheck-like)):

| Paper | DOI | Licence | Results in key | Read and checked | Missed | Real errors | Errors flagged | False alarms | Other items read |
|---|---|---|---|---|---|---|---|---|---|
| s01 | 10.3389/fpsyg.2024.1411747 | CC BY | 25 | 3 | 22 | 2 | 0 | 0 | 0 |
| s02 | 10.3389/fpsyg.2024.1412131 | CC BY | 40 | 4 | 36 | 9 | 2 | 16 | 16 |
| s03 | 10.1371/journal.pone.0296755 | CC BY 4.0 | 26 | 20 | 6 | 2 | 1 | 12 | 10 |
| s04 | 10.1371/journal.pone.0302023 | CC BY 4.0 | 16 | 15 | 1 | 0 | 0 | 0 | 0 |
| s05 | 10.1371/journal.pone.0291979 | CC BY 4.0 | 16 | 0 | 16 | 3 | 0 | 0 | 0 |
| s06 | 10.1371/journal.pone.0296520 | CC BY 4.0 | 29 | 8 | 21 | 0 | 0 | 0 | 0 |
| **Total** | | | **152** | **50** | **102** | **16** | **3** | **28** | **26** |

Per paper (Union: regex first, model reads only what the regex missed):

| Paper | DOI | Licence | Results in key | Read and checked | Missed | Real errors | Errors flagged | False alarms | Other items read |
|---|---|---|---|---|---|---|---|---|---|
| s01 | 10.3389/fpsyg.2024.1411747 | CC BY | 25 | 17 | 8 | 2 | 0 | 0 | 0 |
| s02 | 10.3389/fpsyg.2024.1412131 | CC BY | 40 | 4 | 36 | 9 | 2 | 17 | 211 |
| s03 | 10.1371/journal.pone.0296755 | CC BY 4.0 | 26 | 26 | 0 | 2 | 2 | 13 | 36 |
| s04 | 10.1371/journal.pone.0302023 | CC BY 4.0 | 16 | 15 | 1 | 0 | 0 | 0 | 5 |
| s05 | 10.1371/journal.pone.0291979 | CC BY 4.0 | 16 | 9 | 7 | 3 | 1 | 2 | 21 |
| s06 | 10.1371/journal.pone.0296520 | CC BY 4.0 | 29 | 8 | 21 | 0 | 0 | 0 | 0 |
| **Total** | | | **152** | **79** | **73** | **16** | **5** | **32** | **273** |
