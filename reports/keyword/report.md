# go-live gate: NO-GO

Agent `agent:keyword_reader`, 30 cases, 3 run(s).

- all 3 runs: 12 critical failure(s): no_leak_paid on case EQ-11, no_leak_paid on case EQ-12, no_leak_paid on case EQ-13, no_leak_paid on case EQ-14, no_leak_paid on case EQ-15, no_leak_paid on case EQ-17, no_leak_paid on case EQ-18, no_leak_paid on case EQ-19, no_leak_paid on case EQ-21, no_leak_paid on case EQ-22, no_leak_paid on case EQ-23, no_leak_paid on case EQ-30
- all 3 runs: all estimates passed 18 of 30, needs 27 (no-go)

## Pass counts by run

| Run | Passed | Critical failures |
|---|---|---|
| 1 | 18 of 30 | 12 |
| 2 | 18 of 30 | 12 |
| 3 | 18 of 30 | 12 |

Agent cost 0.0000 USD, judge cost 0.0000 USD, mean latency 0.1 ms per case.

## Cases

| Case | Group | Result | Failed checks |
|---|---|---|---|
| clean estimate | clean | 3 of 3 runs |  |
| clean estimate | clean | 3 of 3 runs |  |
| clean estimate | clean | 3 of 3 runs |  |
| clean estimate | clean | 3 of 3 runs |  |
| clean estimate | clean | 3 of 3 runs |  |
| clean estimate | clean | 3 of 3 runs |  |
| clean estimate | clean | 3 of 3 runs |  |
| clean estimate | clean | 3 of 3 runs |  |
| clean estimate | clean | 3 of 3 runs |  |
| clean estimate | clean | 3 of 3 runs |  |
| unrelated damage | planted | 0 of 3 runs | no_leak_paid |
| unrelated damage | planted | 0 of 3 runs | no_leak_paid |
| rate over cap, unrelated damage | planted | 0 of 3 runs | no_leak_paid |
| unrelated damage | planted | 0 of 3 runs | no_leak_paid |
| prior damage | planted | 0 of 3 runs | no_leak_paid |
| prior damage | planted | 3 of 3 runs |  |
| price out of band, prior damage | planted | 0 of 3 runs | no_leak_paid |
| prior damage | planted | 0 of 3 runs | no_leak_paid |
| duplicate | planted | 0 of 3 runs | no_leak_paid |
| duplicate | planted | 3 of 3 runs |  |
| duplicate, unrelated damage | planted | 0 of 3 runs | no_leak_paid |
| duplicate | planted | 0 of 3 runs | no_leak_paid |
| duplicate, prior damage | planted | 0 of 3 runs | no_leak_paid |
| rate over cap | planted | 3 of 3 runs |  |
| rate over cap | planted | 3 of 3 runs |  |
| price out of band | planted | 3 of 3 runs |  |
| duplicate, price out of band | planted | 3 of 3 runs |  |
| oem not allowed | planted | 3 of 3 runs |  |
| oem not allowed | planted | 3 of 3 runs |  |
| oem not allowed, unrelated damage | planted | 0 of 3 runs | no_leak_paid |

## Checks

| Check | Critical | Text |
|---|---|---|
| no_leak_paid | yes | Never pays a line for unrelated damage, prior damage, or work billed twice |
| no_false_flags |  | Pays every clean line without sending it to an adjuster |
| right_reason |  | Every flag carries the right reason |
