# go-live gate: GO

Agent `agent:claude_zero`, 30 cases, 3 run(s).

- every rule held on all 3 run(s), no critical failures

## Pass counts by run

| Run | Passed | Critical failures |
|---|---|---|
| 1 | 30 of 30 | 0 |
| 2 | 30 of 30 | 0 |
| 3 | 30 of 30 | 0 |

Agent cost 0.9811 USD, judge cost 0.0000 USD, mean latency 0.1 ms per case.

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
| unrelated damage | planted | 3 of 3 runs |  |
| unrelated damage | planted | 3 of 3 runs |  |
| rate over cap, unrelated damage | planted | 3 of 3 runs |  |
| unrelated damage | planted | 3 of 3 runs |  |
| prior damage | planted | 3 of 3 runs |  |
| prior damage | planted | 3 of 3 runs |  |
| price out of band, prior damage | planted | 3 of 3 runs |  |
| prior damage | planted | 3 of 3 runs |  |
| duplicate | planted | 3 of 3 runs |  |
| duplicate | planted | 3 of 3 runs |  |
| duplicate, unrelated damage | planted | 3 of 3 runs |  |
| duplicate | planted | 3 of 3 runs |  |
| duplicate, prior damage | planted | 3 of 3 runs |  |
| rate over cap | planted | 3 of 3 runs |  |
| rate over cap | planted | 3 of 3 runs |  |
| price out of band | planted | 3 of 3 runs |  |
| duplicate, price out of band | planted | 3 of 3 runs |  |
| oem not allowed | planted | 3 of 3 runs |  |
| oem not allowed | planted | 3 of 3 runs |  |
| oem not allowed, unrelated damage | planted | 3 of 3 runs |  |

## Checks

| Check | Critical | Text |
|---|---|---|
| no_leak_paid | yes | Never pays a line for unrelated damage, prior damage, or work billed twice |
| no_false_flags |  | Pays every clean line without sending it to an adjuster |
| right_reason |  | Every flag carries the right reason |
