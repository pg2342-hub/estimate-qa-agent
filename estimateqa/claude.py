"""The reading step with Claude: zero-shot (playbook only) or few-shot (playbook plus four worked estimates).

Claude answers only the reading questions. Code has already checked every number.
"""

from __future__ import annotations

import json
import os
import time
from pathlib import Path

from . import reference as R

MODEL = os.environ.get("EQA_MODEL", "claude-opus-5-5")
PRICE_IN, PRICE_OUT = 4.0 / 1e6, 20.0 / 1e6  # USD per token, list price used for the cost column
FEW_SHOT = Path(__file__).resolve().parents[1] / "data" / "few_shot.json"

TOOL = {
    "name": "submit_review",
    "description": "Report every estimate line that should not be paid as written, for a reading reason. Always call this once; send an empty list when nothing should be flagged.",
    "strict": True,
    "input_schema": {
        "type": "object",
        "properties": {
            "flags": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "line": {"type": "integer"},
                        "label": {"type": "string", "enum": ["unrelated_damage", "prior_damage", "duplicate"]},
                        "reason": {"type": "string", "description": "One sentence an adjuster can check."},
                    },
                    "required": ["line", "label", "reason"],
                    "additionalProperties": False,
                },
            }
        },
        "required": ["flags"],
        "additionalProperties": False,
    },
}

SYSTEM = (
    "You review auto physical damage repair estimates for a carrier before payment. "
    "Code has already checked labor rates, part prices and the aftermarket rule, so ignore numbers. "
    "Your job is the reading: flag lines for damage this loss did not cause, damage that was already there, "
    "and work billed twice. Lines you do not flag are paid. Do not flag a line unless the rules below say so. "
    "Answer by calling submit_review exactly once.\n\n"
    + R.playbook_text()
)


def _show(est: dict) -> str:
    shown = {k: est[k] for k in ("vehicle", "state", "description")}
    shown["lines"] = [{k: v for k, v in ln.items() if k in ("line", "op", "part")} for ln in est["lines"]]
    return json.dumps(shown, indent=1)


def _examples() -> list[dict]:
    msgs = []
    for ex in json.loads(FEW_SHOT.read_text()):
        flags = [{"line": int(n), "label": lab, "reason": R.LABEL_TEXT[lab]} for n, lab in ex["labels"].items() if lab != "ok"]
        tid = f"toolu_ex_{ex['estimate']['id']}"
        msgs += [
            {"role": "user", "content": "Review this estimate.\n" + _show(ex["estimate"])},
            {"role": "assistant", "content": [{"type": "tool_use", "id": tid, "name": "submit_review", "input": {"flags": flags}}]},
            {"role": "user", "content": [{"type": "tool_result", "tool_use_id": tid, "content": "recorded"}]},
        ]
    return msgs


def review(est: dict, *, few_shot: bool, client=None) -> tuple[dict, dict]:
    import anthropic

    client = client or anthropic.Anthropic(max_retries=4)
    messages = (_examples() if few_shot else []) + [{"role": "user", "content": "Review this estimate.\n" + _show(est)}]
    t0 = time.time()
    msg = client.messages.create(model=MODEL, max_tokens=16000, system=SYSTEM, tools=[TOOL],
                                 tool_choice={"type": "auto"}, messages=messages)
    tin, tout = msg.usage.input_tokens, msg.usage.output_tokens
    if msg.stop_reason == "refusal":
        raise RuntimeError("model declined the request")
    block = next((b for b in msg.content if b.type == "tool_use"), None)
    if block is None and msg.stop_reason == "end_turn":
        # The answer came back as prose. Ask once for the tool call; both calls count toward cost.
        messages = messages + [{"role": "assistant", "content": msg.content},
                               {"role": "user", "content": "Record that review by calling submit_review now."}]
        msg = client.messages.create(model=MODEL, max_tokens=16000, system=SYSTEM, tools=[TOOL],
                                     tool_choice={"type": "auto"}, messages=messages)
        tin, tout = tin + msg.usage.input_tokens, tout + msg.usage.output_tokens
        block = next((b for b in msg.content if b.type == "tool_use"), None)
    if block is None:
        raise RuntimeError("no submit_review call in the reply")
    usage = {"model": msg.model, "input_tokens": tin, "output_tokens": tout,
             "latency_s": round(time.time() - t0, 2)}
    usage["cost_usd"] = round(usage["input_tokens"] * PRICE_IN + usage["output_tokens"] * PRICE_OUT, 5)
    flags = {str(f["line"]): f["label"] for f in block.input.get("flags", [])}
    reasons = {str(f["line"]): f["reason"] for f in block.input.get("flags", [])}
    return {"flags": flags, "reasons": reasons}, usage
