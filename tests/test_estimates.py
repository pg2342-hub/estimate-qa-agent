import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from estimateqa import reference as R  # noqa: E402
from estimateqa.generate import POOLS, make_estimate  # noqa: E402
from estimateqa.rules import dollars_held, finalize, rule_flags  # noqa: E402

CASES = [json.loads(x) for x in (ROOT / "data" / "eval_cases.jsonl").read_text().splitlines()]


def est(cid):
    return json.loads((ROOT / "data" / "estimates" / f"{cid}.json").read_text())


def test_thirty_cases_ten_clean():
    assert len(CASES) == 30
    assert sum(1 for c in CASES if not c["expected"]["flags"]) == 10


def test_code_checks_match_the_answer_key_exactly():
    for c in CASES:
        want = {n: lab for n, lab in c["expected"]["flags"].items() if lab in R.RULE_LABELS}
        got = rule_flags(est(c["id"]))
        assert {n: lab for n, lab in got.items() if n in c["expected"]["flags"]} == want, c["id"]
        assert set(got) <= set(c["expected"]["flags"]), c["id"]


def test_perfect_reader_passes_and_reading_label_wins():
    for c in CASES:
        judged = {n: lab for n, lab in c["expected"]["flags"].items() if lab in R.JUDGMENT_LABELS}
        assert finalize(est(c["id"]), judged)["flags"] == c["expected"]["flags"], c["id"]


def test_reader_cannot_invent_a_numeric_label():
    e = est("EQ-01")
    out = finalize(e, {"1": "price_out_of_band"})
    assert out["flags"] == {} and out["verdict"] == "pay as written"


def test_dollars_held_counts_only_the_overage_for_numbers():
    e = est("EQ-24")
    n, lab = next(iter(CASES[23]["expected"]["flags"].items()))
    assert lab == "rate_over_cap"
    ln = next(x for x in e["lines"] if str(x["line"]) == n)
    assert dollars_held(e, {n: lab}) == ln["hours"] * (ln["rate"] - R.RATE_CAPS[e["state"]][ln["labor_type"]])


def test_wording_pools_do_not_overlap():
    for part in ("zone", "frame", "prior", "noise"):
        tr, ev = POOLS["train"][part], POOLS["eval"][part]
        flat = lambda x: set(sum(x.values(), [])) if isinstance(x, dict) else set(x)  # noqa: E731
        assert not flat(tr) & flat(ev), part
    train_text = (ROOT / "data" / "train_lines.jsonl").read_text()
    for phrases in POOLS["eval"]["zone"].values():
        for p in phrases:
            assert p not in train_text


def test_generator_is_deterministic():
    a = make_estimate("eval", "X", random.Random(5), {"inject": ["duplicate"]})
    b = make_estimate("eval", "X", random.Random(5), {"inject": ["duplicate"]})
    assert a == b
