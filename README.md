# estimate-qa-agent

[![ci](https://github.com/pg2342-hub/estimate-qa-agent/actions/workflows/ci.yml/badge.svg)](https://github.com/pg2342-hub/estimate-qa-agent/actions/workflows/ci.yml)

**Demo: https://pranavgudise.dev/estimate-qa-agent/**

A body shop sends an auto repair estimate, and before the carrier pays it someone has to read every line. Some checks are arithmetic: is the labor rate above the state cap, is a part priced above its range, is an OEM part billed where the carrier requires certified aftermarket. Code does those. The rest is reading: does this line belong to the damage this loss describes, was that panel already damaged, is the same work billed twice under a different name. This repo compares three ways to do the reading on the same 30 estimates, with code checking the numbers for all of them:

- **Claude, zero-shot**: the carrier's playbook and the estimate.
- **Claude, few-shot**: the same, plus four worked estimates.
- **A fine-tuned small model**: MiniLM (22M parameters) fine-tuned on CPU in GitHub Actions on labeled lines from 900 other estimates.

The graded estimates are written in wording the fine-tuned model never saw: different loss narratives, "driver side" instead of "left side", "RR BUMPER COVER" instead of "Rear bumper cover". The same model is also scored on 30 held-out estimates in its training wording, so the gap between the two is the price of new phrasing.

## Results

RESULTS_TABLE

## The gate

Each reader runs the 30 estimates three times, graded by [golive-gate](https://pypi.org/project/golive-gate/). An estimate passes when every flag is right and no clean line is sent to an adjuster. The gate needs 27 of 30 on every run, and one paid line for unrelated damage, prior damage, or a duplicate anywhere blocks go-live.

## What is in here

| Path | What it does |
|---|---|
| `estimateqa/reference.py` | The playbook: state labor caps, part price ranges, the aftermarket rule (all invented) |
| `estimateqa/rules.py` | Code checks for the numbers, the keyword baseline, and the merge that lets code own the numbers |
| `estimateqa/claude.py` | The Claude call, zero-shot or few-shot, through one `submit_review` tool |
| `scripts/finetune.py` | Fine-tunes MiniLM on CPU and labels the graded and held-out estimates |
| `estimateqa/generate.py`, `scripts/make_cases.py` | Writes the estimates, the answer key, and the training lines in two separate wording pools |
| `golive.yml`, `gate.yml`, `checks.py` | The eval set, the gate and the checks |
| `runs/` | Recorded runs, replayed offline in CI through the same code checks |
| `scripts/compare.py` | One table across readers: estimates right, lines caught, false flags, cost and time |

## Run it

Python 3.12.

```
pip install -r requirements.txt
pytest -q
golive run golive.yml --agent agent:keyword_reader --out reports/keyword
golive run golive.yml --agent agent:claude_zero --out reports/claude_zero     # recorded runs, no key
python scripts/compare.py
ANTHROPIC_API_KEY=... python scripts/record_claude.py --runs 3 --mode both
python scripts/finetune.py        # needs torch and transformers; runs in the fine-tune workflow
```

## Data

Every estimate, vehicle, shop line, loss description, labor cap, price range and the aftermarket rule are invented for this build. MiniLM is the public `sentence-transformers/all-MiniLM-L6-v2` checkpoint.
