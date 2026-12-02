"""Writes the 30 graded estimates (eval wording) and the fine-tuning set (train wording).

python scripts/make_cases.py
"""

from __future__ import annotations

import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from estimateqa.generate import line_text, make_estimate  # noqa: E402
from estimateqa.reference import JUDGMENT_LABELS  # noqa: E402

# 30 graded estimates: 10 clean, 20 with planted problems, some with two.
EVAL_PLANS = [
    {}, {}, {}, {}, {}, {}, {}, {}, {}, {},
    {"inject": ["unrelated_damage"]}, {"inject": ["unrelated_damage"]}, {"inject": ["unrelated_damage", "rate_over_cap"]},
    {"inject": ["unrelated_damage"]}, {"inject": ["prior_damage"]}, {"inject": ["prior_damage"]},
    {"inject": ["prior_damage", "price_out_of_band"]}, {"inject": ["prior_damage"]},
    {"inject": ["duplicate"]}, {"inject": ["duplicate"]}, {"inject": ["duplicate", "unrelated_damage"]},
    {"inject": ["duplicate"]}, {"inject": ["duplicate", "prior_damage"]},
    {"inject": ["rate_over_cap"]}, {"inject": ["rate_over_cap"]},
    {"inject": ["price_out_of_band"]}, {"inject": ["price_out_of_band", "duplicate"]},
    {"inject": ["oem_not_allowed"], "year": 2019, "zone": "front"}, {"inject": ["oem_not_allowed"], "year": 2016, "zone": "rear"},
    {"inject": ["oem_not_allowed", "unrelated_damage"], "year": 2020, "zone": "rear"},
]
KINDS = ["unrelated_damage", "prior_damage", "duplicate", "rate_over_cap", "price_out_of_band", "oem_not_allowed"]


def main() -> None:
    data = ROOT / "data"
    (data / "estimates").mkdir(parents=True, exist_ok=True)
    rng = random.Random(20261202)
    cases = []
    for i, plan in enumerate(EVAL_PLANS, 1):
        cid = f"EQ-{i:02d}"
        e = make_estimate("eval", cid, rng, plan)
        (data / "estimates" / f"{cid}.json").write_text(json.dumps(e["estimate"], indent=2) + "\n")
        flags = {str(n): k["label"] for n, k in e["key"].items() if k["label"] != "ok"}
        kinds = sorted(set(flags.values()))
        cases.append({"id": cid, "input": {"id": cid}, "expected": {"flags": flags},
                      "group": "clean" if not flags else "planted",
                      "title": "clean estimate" if not flags else ", ".join(k.replace("_", " ") for k in kinds)})
    (data / "eval_cases.jsonl").write_text("".join(json.dumps(c) + "\n" for c in cases))

    trng = random.Random(7)
    rows = []
    for i in range(900):
        inject = [k for k in KINDS if trng.random() < 0.16]
        plan = {"inject": inject}
        if "oem_not_allowed" in inject:
            plan.update(year=trng.randint(2013, 2022), zone=trng.choice(["front", "rear"]))
        e = make_estimate("train", f"TR-{i:03d}", trng, plan)
        for ln in e["estimate"]["lines"]:
            label = e["key"][ln["line"]]["label"]
            rows.append({"text": line_text(e["estimate"], ln), "label": label if label in JUDGMENT_LABELS else "ok", "estimate": e["estimate"]["id"]})
    (data / "train_lines.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    # a few whole training estimates, for the few-shot prompt
    fs = []
    frng = random.Random(11)
    for i, inject in enumerate([["unrelated_damage"], ["prior_damage"], ["duplicate"], []]):
        e = make_estimate("train", f"FS-{i}", frng, {"inject": inject})
        fs.append({"estimate": e["estimate"], "labels": {str(n): (k["label"] if k["label"] in JUDGMENT_LABELS else "ok") for n, k in e["key"].items()}})
    (data / "few_shot.json").write_text(json.dumps(fs, indent=2) + "\n")
    counts = {}
    for r in rows:
        counts[r["label"]] = counts.get(r["label"], 0) + 1
    print(f"{len(cases)} graded estimates, {sum(len(c['expected']['flags']) for c in cases)} flagged lines; train lines {len(rows)} {counts}")


if __name__ == "__main__":
    main()
