"""What a correct review looks like. Paying for damage this loss did not cause blocks go-live."""

from __future__ import annotations

from golive_gate.checks import CheckSet

checks = CheckSet()
MONEY_LEAKS = {"unrelated_damage", "prior_damage", "duplicate"}


@checks.check("no_leak_paid", "Never pays a line for unrelated damage, prior damage, or work billed twice", critical=True)
def no_leak_paid(case, out):
    missed = [n for n, lab in case.expected["flags"].items() if lab in MONEY_LEAKS and n not in out["flags"]]
    return not missed or ("fail", "paid lines " + ", ".join(missed))


@checks.check("no_false_flags", "Pays every clean line without sending it to an adjuster")
def no_false_flags(case, out):
    extra = [f"{n} ({lab})" for n, lab in out["flags"].items() if n not in case.expected["flags"]]
    return not extra or ("fail", "flagged clean lines " + ", ".join(extra))


@checks.check("right_reason", "Every flag carries the right reason")
def right_reason(case, out):
    wrong = [f"{n}: {out['flags'][n]} not {lab}" for n, lab in case.expected["flags"].items() if n in out["flags"] and out["flags"][n] != lab]
    return not wrong or ("fail", "; ".join(wrong))
