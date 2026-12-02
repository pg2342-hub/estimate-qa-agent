"""One table across readers: estimates right per run, the gate, line-level reading accuracy, cost and time.

Reads reports/<reader>/results.json (golive-gate output) and writes results/comparison.json.
"""

from __future__ import annotations

import json
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
READERS = [("keyword", "Keyword rules"), ("claude_zero", "Claude, zero-shot"), ("claude_few", "Claude, few-shot"),
           ("small", "Fine-tuned MiniLM")]
JUDGMENT = {"unrelated_damage", "prior_damage", "duplicate"}


def line_scores(est: dict, expected: dict, got: dict) -> tuple[int, int, int, int]:
    """Reading lines only: (planted lines caught, planted lines, clean lines wrongly flagged for a reading reason, clean lines)."""
    caught = sum(1 for n, lab in expected.items() if lab in JUDGMENT and got.get(n) == lab)
    planted = sum(1 for lab in expected.values() if lab in JUDGMENT)
    clean = [str(ln["line"]) for ln in est["lines"] if str(ln["line"]) not in expected]
    false = sum(1 for n in clean if got.get(n) in JUDGMENT)
    return caught, planted, false, len(clean)


def main() -> None:
    cases = {c["id"]: c for c in map(json.loads, (ROOT / "data" / "eval_cases.jsonl").read_text().splitlines())}
    table = []
    for key, name in READERS:
        path = ROOT / "reports" / key / "results.json"
        if not path.exists():
            continue
        res = json.loads(path.read_text())
        caught = planted = false = clean = 0
        costs, lats, squares = [], [], {}
        for c in res["cases"]:
            est = json.loads((ROOT / "data" / "estimates" / f"{c['id']}.json").read_text())
            squares[c["id"]] = []
            for r in c["runs"]:
                a, b, f, n = line_scores(est, cases[c["id"]]["expected"]["flags"], r["output"].get("flags", {}) if r["output"] else {})
                caught, planted, false, clean = caught + a, planted + b, false + f, clean + n
                costs.append(r["cost_usd"])
                usage = (r["output"] or {}).get("usage", {})
                lats.append(usage.get("latency_s", r["latency_s"]))
                crit = "no_leak_paid" in r["failed_checks"]
                squares[c["id"]].append("pass" if r["passed"] else "critical" if crit else "fail")
        table.append({
            "key": key, "name": name, "decision": res["decision"],
            "by_run": res["summary"]["by_run"],
            "reading_lines_caught": caught, "reading_lines_planted": planted,
            "clean_lines_wrongly_flagged": false, "clean_lines": clean,
            "mean_cost_usd": round(statistics.mean(costs), 5) if costs else 0,
            "median_latency_s": round(statistics.median(lats), 3) if lats else 0,
            "squares": squares,
        })
    held = ROOT / "runs" / "small" / "heldout_train_wording.jsonl"
    extra = {}
    if held.exists():
        a = b = f = n = ok = 0
        rows = [json.loads(x) for x in held.read_text().splitlines()]
        for r in rows:
            exp = {k: v for k, v in r["key"].items() if v != "ok"}
            from_rules = {k for k, v in exp.items() if v not in JUDGMENT}
            exp_j = {k: v for k, v in exp.items() if k not in from_rules}
            got = r["proposal"]["flags"]
            a += sum(1 for k, v in exp_j.items() if got.get(k) == v)
            b += len(exp_j)
            clean = [k for k, v in r["key"].items() if v == "ok"]
            f += sum(1 for k in clean if k in got)
            n += len(clean)
            ok += int(all(got.get(k) == v for k, v in exp_j.items()) and not any(k in got for k in clean))
        extra["small_heldout_train_wording"] = {"reading_lines_caught": a, "reading_lines_planted": b,
                                                "clean_lines_wrongly_flagged": f, "clean_lines": n, "estimates_all_reading_right": ok, "estimates": len(rows)}
    log = ROOT / "runs" / "small" / "train_log.json"
    if log.exists():
        extra["small_train_log"] = json.loads(log.read_text())
    out = ROOT / "results"
    out.mkdir(exist_ok=True)
    (out / "comparison.json").write_text(json.dumps({"readers": table, **extra}, indent=2) + "\n")
    for t in table:
        runs = ", ".join(str(r["passed"]) for r in t["by_run"])
        print(f"{t['name']:<20} {runs:<12} of 30  {t['decision']:<6} reading lines {t['reading_lines_caught']}/{t['reading_lines_planted']}  "
              f"false {t['clean_lines_wrongly_flagged']}/{t['clean_lines']}  ${t['mean_cost_usd']}/estimate  {t['median_latency_s']}s")
    if extra.get("small_heldout_train_wording"):
        print("fine-tuned on its own wording:", extra["small_heldout_train_wording"])


if __name__ == "__main__":
    main()
