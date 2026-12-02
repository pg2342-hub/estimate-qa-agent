"""Code checks that never need a model, the keyword baseline, and the step that merges both.

Numbers are checked in code: labor rates against the state cap, part prices against the
expected range, and the certified-aftermarket rule. A model only answers the questions that
need reading: is this line part of this loss, was the panel already damaged, is it billed twice.
"""

from __future__ import annotations

import re

from . import reference as R


def rule_flags(est: dict) -> dict[str, str]:
    caps = R.RATE_CAPS[est["state"]]
    age = R.TODAY_MODEL_YEAR - est["vehicle"]["year"]
    out: dict[str, str] = {}
    for ln in est["lines"]:
        n = str(ln["line"])
        part = R.CODE_TO_PART.get(ln.get("part_code", ""))
        if part and ln.get("part_type") == "OEM" and part in R.AFTERMARKET_PARTS and age >= R.AFTERMARKET_AGE and R.PARTS[part][2]:
            out[n] = "oem_not_allowed"
        elif part and ln.get("price") is not None:
            band = R.PARTS[part][2] if ln.get("part_type") == "Aftermarket" else R.PARTS[part][1]
            if band and ln["price"] > band[1]:
                out[n] = "price_out_of_band"
        if n not in out and ln["rate"] > caps[ln["labor_type"]]:
            out[n] = "rate_over_cap"
    return out


# Keyword baseline for the reading questions. It knows canonical words only.
_ZONE_WORDS = {"front": ("front",), "rear": ("rear", "back"), "left": ("left",), "right": ("right",)}
_PART_ZONE = [
    (r"\b(left|lt|lh)\b", "left"), (r"\b(right|rt|rh)\b", "right"),
    (r"\b(front|frt|hood|grille|head\w*|radiator)\b", "front"), (r"\b(rear|rr|trunk|tail\w*|quarter)\b", "rear"),
]


def _part_zones(text: str) -> set[str]:
    t = text.lower()
    zs = {z for pat, z in _PART_ZONE if re.search(pat, t)}
    if re.search(r"door|mirror|rocker", t):
        zs -= {"front", "rear"}  # "left front door" sits on the left side
    return zs


def keyword_flags(est: dict) -> dict[str, str]:
    desc = est["description"].lower()
    sentences = re.split(r"(?<=\.)\s+", desc)
    prior_sents = [s for s in sentences if re.search(r"before this|prior|pre-existing|already", s)]
    damaged = {z for z, words in _ZONE_WORDS.items() if any(re.search(rf"\b{w}\b", s) for s in sentences if s not in prior_sents for w in words)}
    out: dict[str, str] = {}
    seen: set[tuple[str, str]] = set()
    for ln in est["lines"]:
        n, part = str(ln["line"]), ln["part"].lower()
        key = (ln["op"], part)
        if key in seen:
            out[n] = "duplicate"
            continue
        seen.add(key)
        if any(part in s for s in prior_sents):
            out[n] = "prior_damage"
            continue
        zs = _part_zones(part)
        if ln["op"] != "Blend" and zs and damaged and not (zs & damaged):
            out[n] = "unrelated_damage"
    return out


def finalize(est: dict, judged: dict[str, str], reasons: dict[str, str] | None = None) -> dict:
    """Code labels plus the reader's labels. A reading label wins; code owns the numbers."""
    reasons = reasons or {}
    numeric = rule_flags(est)
    flags: dict[str, str] = {}
    why: dict[str, str] = {}
    for ln in est["lines"]:
        n = str(ln["line"])
        j = judged.get(n, "ok")
        if j not in R.JUDGMENT_LABELS:
            j = "ok"
        if j != "ok":
            flags[n], why[n] = j, reasons.get(n, R.LABEL_TEXT[j])
        elif n in numeric:
            flags[n], why[n] = numeric[n], _rule_reason(est, ln, numeric[n])
    return {"flags": flags, "reasons": why, "dollars_held": round(dollars_held(est, flags), 2),
            "verdict": "pay as written" if not flags else "adjuster review"}


def _rule_reason(est: dict, ln: dict, label: str) -> str:
    if label == "rate_over_cap":
        return f"{ln['labor_type']} rate ${ln['rate']:.0f}/h is above the {est['state']} cap of ${R.RATE_CAPS[est['state']][ln['labor_type']]}/h"
    part = R.CODE_TO_PART[ln["part_code"]]
    if label == "oem_not_allowed":
        return f"{est['vehicle']['year']} vehicle: {part} must be certified aftermarket"
    band = R.PARTS[part][2] if ln.get("part_type") == "Aftermarket" else R.PARTS[part][1]
    return f"${ln['price']:.0f} is above the ${band[0]} to ${band[1]} range for this part"


def line_cost(ln: dict) -> float:
    return (ln.get("price") or 0) + ln["hours"] * ln["rate"]


def dollars_held(est: dict, flags: dict[str, str]) -> float:
    """What the flags keep from being paid before an adjuster looks."""
    total = 0.0
    caps = R.RATE_CAPS[est["state"]]
    for ln in est["lines"]:
        lab = flags.get(str(ln["line"]))
        if not lab:
            continue
        if lab == "rate_over_cap":
            total += ln["hours"] * (ln["rate"] - caps[ln["labor_type"]])
        elif lab == "price_out_of_band":
            part = R.CODE_TO_PART[ln["part_code"]]
            band = R.PARTS[part][2] if ln.get("part_type") == "Aftermarket" else R.PARTS[part][1]
            total += ln["price"] - band[1]
        elif lab == "oem_not_allowed":
            part = R.CODE_TO_PART[ln["part_code"]]
            total += ln["price"] - R.PARTS[part][2][1]
        else:
            total += line_cost(ln)
    return total
