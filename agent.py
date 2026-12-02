"""Readers graded by golive-gate. Each one answers the reading questions; code checks the numbers for all of them.

keyword_reader   matches canonical words (front, rear, left, right) and exact repeats
claude_zero      Claude with the playbook only (recorded runs in runs/claude_zero)
claude_few       Claude with the playbook and four worked estimates (runs/claude_few)
small_finetuned  MiniLM fine-tuned on 2,400 lines in other wording (runs/small)
claude_live      a live zero-shot call (needs ANTHROPIC_API_KEY)
"""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

from golive_gate.runner import Response

from estimateqa.rules import finalize, keyword_flags

ROOT = Path(__file__).resolve().parent
_calls: dict[tuple[str, str], int] = defaultdict(int)


def load(cid: str) -> dict:
    return json.loads((ROOT / "data" / "estimates" / f"{cid}.json").read_text())


def keyword_reader(case_input: dict) -> dict:
    est = load(case_input["id"])
    return finalize(est, keyword_flags(est))


def _replay(folder: str, cid: str, *, fixed_run: int | None = None) -> Response:
    _calls[(folder, cid)] += 1
    run = fixed_run or _calls[(folder, cid)]
    rows = (ROOT / "runs" / folder / f"eval_run{run}.jsonl").read_text().splitlines()
    rec = next(r for r in map(json.loads, rows) if r["id"] == cid)
    out = finalize(load(cid), rec["proposal"]["flags"], rec["proposal"].get("reasons"))
    out["usage"] = rec["usage"]
    if rec.get("error"):
        out["error"] = rec["error"]
    return Response(output=out, cost_usd=rec["usage"].get("cost_usd", 0.0))


def claude_zero(case_input: dict) -> Response:
    return _replay("claude_zero", case_input["id"])


def claude_few(case_input: dict) -> Response:
    return _replay("claude_few", case_input["id"])


def small_finetuned(case_input: dict) -> Response:
    # The fine-tuned model is deterministic, so its one recorded pass stands for all three runs.
    return _replay("small", case_input["id"], fixed_run=1)


def claude_live(case_input: dict) -> Response:
    from estimateqa.claude import review

    est = load(case_input["id"])
    proposal, usage = review(est, few_shot=False)
    out = finalize(est, proposal["flags"], proposal["reasons"])
    out["usage"] = usage
    return Response(output=out, cost_usd=usage["cost_usd"])
