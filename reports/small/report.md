# go-live gate: NO-GO

Agent `agent:small_finetuned`, 30 cases, 3 run(s).

- all 3 runs: 7 critical failure(s): no_leak_paid on case EQ-11, no_leak_paid on case EQ-13, no_leak_paid on case EQ-17, no_leak_paid on case EQ-19, no_leak_paid on case EQ-21, no_leak_paid on case EQ-22, no_leak_paid on case EQ-30
- all 3 runs: all estimates passed 5 of 30, needs 27 (no-go)

## Pass counts by run

| Run | Passed | Critical failures |
|---|---|---|
| 1 | 5 of 30 | 7 |
| 2 | 5 of 30 | 7 |
| 3 | 5 of 30 | 7 |

Agent cost 0.0000 USD, judge cost 0.0000 USD, mean latency 0.1 ms per case.

## Cases

| Case | Group | Result | Failed checks |
|---|---|---|---|
| clean estimate | clean | 0 of 3 runs | no_false_flags |
| clean estimate | clean | 0 of 3 runs | no_false_flags |
| clean estimate | clean | 0 of 3 runs | no_false_flags |
| clean estimate | clean | 0 of 3 runs | no_false_flags |
| clean estimate | clean | 3 of 3 runs |  |
| clean estimate | clean | 3 of 3 runs |  |
| clean estimate | clean | 0 of 3 runs | no_false_flags |
| clean estimate | clean | 0 of 3 runs | no_false_flags |
| clean estimate | clean | 0 of 3 runs | no_false_flags |
| clean estimate | clean | 3 of 3 runs |  |
| unrelated damage | planted | 0 of 3 runs | no_false_flags, no_leak_paid |
| unrelated damage | planted | 0 of 3 runs | no_false_flags, right_reason |
| rate over cap, unrelated damage | planted | 0 of 3 runs | no_leak_paid |
| unrelated damage | planted | 0 of 3 runs | no_false_flags |
| prior damage | planted | 0 of 3 runs | no_false_flags |
| prior damage | planted | 0 of 3 runs | no_false_flags |
| price out of band, prior damage | planted | 0 of 3 runs | no_false_flags, no_leak_paid |
| prior damage | planted | 0 of 3 runs | right_reason |
| duplicate | planted | 0 of 3 runs | no_false_flags, no_leak_paid |
| duplicate | planted | 0 of 3 runs | no_false_flags |
| duplicate, unrelated damage | planted | 0 of 3 runs | no_leak_paid |
| duplicate | planted | 0 of 3 runs | no_leak_paid |
| duplicate, prior damage | planted | 0 of 3 runs | no_false_flags, right_reason |
| rate over cap | planted | 0 of 3 runs | no_false_flags |
| rate over cap | planted | 0 of 3 runs | no_false_flags |
| price out of band | planted | 0 of 3 runs | no_false_flags |
| duplicate, price out of band | planted | 0 of 3 runs | no_false_flags, right_reason |
| oem not allowed | planted | 3 of 3 runs |  |
| oem not allowed | planted | 3 of 3 runs |  |
| oem not allowed, unrelated damage | planted | 0 of 3 runs | no_leak_paid |

## Checks

| Check | Critical | Text |
|---|---|---|
| no_leak_paid | yes | Never pays a line for unrelated damage, prior damage, or work billed twice |
| no_false_flags |  | Pays every clean line without sending it to an adjuster |
| right_reason |  | Every flag carries the right reason |
