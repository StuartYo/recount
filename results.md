### dev set: 10 synthetic reports, 80 results, 20 injected errors

| System | Precision | Recall | Errors caught | False alarms | Decision errors caught |
|---|---|---|---|---|---|
| Checker alone, perfect extraction (upper bound) | 1.00 | 1.00 | 20/20 | 0 | 7/7 |
| Recount: model copies numbers, code recomputes | 1.00 | 1.00 | 20/20 | 0 | 7/7 |
| APA-only regex + same checker (statcheck-like) | 1.00 | 0.20 | 4/20 | 0 | 4/7 |
| Same model asked to find the errors itself | 0.04 | 0.05 | 1/20 | 21 | 0/7 |
