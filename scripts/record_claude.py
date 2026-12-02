"""Record live Claude runs over the 30 graded estimates, zero-shot and few-shot.

    ANTHROPIC_API_KEY=... python scripts/record_claude.py --runs 3 --mode both

Writes runs/claude_zero/eval_run{k}.jsonl and runs/claude_few/eval_run{k}.jsonl.
CI replays these through the same code checks and grading, so the gate needs no key.
"""

from __future__ import annotations

import argparse
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import anthropic  # noqa: E402

from estimateqa.claude import review  # noqa: E402


def record(ids: list[str], few: bool, path: Path, client) -> None:
    def one(cid: str) -> dict:
        est = json.loads((ROOT / "data" / "estimates" / f"{cid}.json").read_text())
        err = ""
        for _ in range(3):
            try:
                proposal, usage = review(est, few_shot=few, client=client)
                return {"id": cid, "proposal": proposal, "usage": usage}
            except Exception as exc:  # retried, then recorded as an error
                err = f"{type(exc).__name__}: {exc}"
        return {"id": cid, "proposal": {"flags": {}, "reasons": {}}, "usage": {"cost_usd": 0, "latency_s": 0}, "error": err}

    with ThreadPoolExecutor(max_workers=6) as pool:
        rows = list(pool.map(one, ids))
    path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--mode", choices=["zero", "few", "both"], default="both")
    args = ap.parse_args()
    ids = [json.loads(x)["id"] for x in (ROOT / "data" / "eval_cases.jsonl").read_text().splitlines()]
    client = anthropic.Anthropic(max_retries=4)
    modes = ["zero", "few"] if args.mode == "both" else [args.mode]
    for mode in modes:
        out = ROOT / "runs" / f"claude_{mode}"
        out.mkdir(parents=True, exist_ok=True)
        for k in range(1, args.runs + 1):
            record(ids, mode == "few", out / f"eval_run{k}.jsonl", client)
            print(f"{mode}: run {k} recorded", flush=True)


if __name__ == "__main__":
    main()
