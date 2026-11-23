### dev set: 10 synthetic reports, 80 results, 20 injected errors

| System | Precision | Recall | Errors caught | False alarms | Decision errors caught |
|---|---|---|---|---|---|
| Checker alone, perfect extraction (upper bound) | 1.00 | 1.00 | 20/20 | 0 | 7/7 |
| Recount: model copies numbers, code recomputes | 1.00 | 1.00 | 20/20 | 0 | 7/7 |
| APA-only regex + same checker (statcheck-like) | 1.00 | 0.20 | 4/20 | 0 | 4/7 |
| Same model asked to find the errors itself | 0.04 | 0.05 | 1/20 | 21 | 0/7 |

### holdout set: 8 synthetic reports, 77 results, 14 injected errors

| System | Precision | Recall | Errors caught | False alarms | Decision errors caught |
|---|---|---|---|---|---|
| Checker alone, perfect extraction (upper bound) | 1.00 | 1.00 | 14/14 | 0 | 4/4 |
| Recount: model copies numbers, code recomputes | 0.92 | 0.86 | 12/14 | 1 | 4/4 |
| APA-only regex + same checker (statcheck-like) | 1.00 | 0.21 | 3/14 | 0 | 2/4 |
| Same model asked to find the errors itself | 0.36 | 0.29 | 4/14 | 7 | 1/4 |
