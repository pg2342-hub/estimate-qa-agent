"""Writes synthetic repair estimates with an answer key.

Two wording pools: TRAIN wording builds the fine-tuning set, EVAL wording builds the 30
graded estimates. Loss narratives, zone phrases, part-name spellings and prior-damage notes
never overlap between the pools, so the fine-tuned model is graded on phrasing it never saw.
"""

from __future__ import annotations

import random
from dataclasses import dataclass

from . import reference as R

VEHICLES = [
    ("Toyota", "Camry"), ("Honda", "Civic"), ("Nissan", "Altima"), ("Hyundai", "Elantra"),
    ("Kia", "Optima"), ("Chevrolet", "Malibu"), ("Ford", "Fusion"), ("Toyota", "Corolla"),
    ("Honda", "Accord"), ("Nissan", "Sentra"), ("Chevrolet", "Cruze"), ("Mazda", "Mazda3"),
]
STATES = ("CA", "TX", "IL")
PAINTED = {
    "front bumper cover", "rear bumper cover", "hood", "trunk lid", "left fender", "right fender",
    "left quarter panel", "right quarter panel", "left front door", "left rear door", "right front door",
    "right rear door", "rear body panel", "left rocker panel", "right rocker panel",
}
STRUCTURAL = {"front bumper reinforcement", "rear bumper reinforcement", "radiator support"}

POOLS = {
    "train": {
        "zone": {
            "front": ["the front bumper area", "the front end", "the front of the vehicle"],
            "rear": ["the rear bumper area", "the rear end", "the back of the vehicle"],
            "left": ["the left side", "the left doors", "the left-hand side"],
            "right": ["the right side", "the right doors", "the right-hand side"],
        },
        "story": {
            "front": ["Insured hit the vehicle ahead in stop-and-go traffic.", "Insured struck a pole while parking."],
            "rear": ["Insured was rear-ended at a stop light.", "Another driver backed into the insured in a lot."],
            "left": ["Another car sideswiped the insured while merging.", "A shopping cart rolled into the insured car."],
            "right": ["Insured scraped a concrete pillar in a garage.", "Another vehicle clipped the insured while changing lanes."],
        },
        "frame": ["{story} Damage is to {zones}.", "{story} Photos show damage to {zones}.", "Loss: {story} Impact to {zones}."],
        "prior": [
            "Photos also show an older dent on the {panel} that was there before this loss.",
            "Insured says the {panel} was already damaged before this accident.",
        ],
        "noise": [
            "Photos also show an older chip on the windshield that was there before this loss.",
            "Insured mentions a prior repair to the roof two years ago.",
        ],
        "name": {
            "front bumper cover": ["Front bumper cover", "Bumper cover, front"],
            "rear bumper cover": ["Rear bumper cover", "Bumper cover, rear"],
            "front bumper reinforcement": ["Front bumper reinforcement", "Reinforcement, front bumper"],
            "rear bumper reinforcement": ["Rear bumper reinforcement", "Reinforcement, rear bumper"],
            "left headlamp": ["Left headlamp assembly", "Headlamp, left"],
            "right headlamp": ["Right headlamp assembly", "Headlamp, right"],
            "left tail lamp": ["Left tail lamp", "Tail lamp, left"],
            "right tail lamp": ["Right tail lamp", "Tail lamp, right"],
        },
    },
    "eval": {
        "zone": {
            "front": ["the nose of the car", "the grille and headlight area", "the leading edge"],
            "rear": ["the tail end", "the trunk and bumper area", "the rear fascia area"],
            "left": ["the driver side", "the driver-side doors", "the driver's flank"],
            "right": ["the passenger side", "the passenger doors", "the passenger flank"],
        },
        "story": {
            "front": ["Claimant says the insured ran into her at a four-way stop.", "Insured slid on ice into a guardrail."],
            "rear": ["A pickup tapped the insured from behind at a drive-through.", "Insured was hit from behind while waiting to turn."],
            "left": ["A delivery van brushed the insured car in a narrow alley.", "Insured's car was struck by a door-swinging neighbor vehicle."],
            "right": ["Insured misjudged a parking structure ramp wall.", "A scooter rider fell against the insured car."],
        },
        "frame": ["{story} Adjuster notes put the damage on {zones}.", "Per the FNOL call: {story} Harm is limited to {zones}.", "{story} Field photos: {zones} affected."],
        "prior": [
            "Field photos show rust and an old crease on the {panel}, predating this claim.",
            "The {panel} damage appears in a 2025 inspection photo, so it is pre-existing.",
        ],
        "noise": [
            "Field photos show faded clear coat on the roof that is older than this claim.",
            "A 2025 inspection photo shows a cracked windshield, unrelated to this claim.",
        ],
        "name": {
            "front bumper cover": ["Front fascia", "FRT BUMPER COVER"],
            "rear bumper cover": ["Rear fascia", "RR BUMPER COVER"],
            "front bumper reinforcement": ["FRT impact bar", "Front rebar"],
            "rear bumper reinforcement": ["RR impact bar", "Rear rebar"],
            "left headlamp": ["LT headlight", "Headlight assy LH"],
            "right headlamp": ["RT headlight", "Headlight assy RH"],
            "left tail lamp": ["LT taillight", "Taillight LH"],
            "right tail lamp": ["RT taillight", "Taillight RH"],
        },
    },
}

PANEL_WORDS = {
    "train": {p: p for p in R.PARTS},
    "eval": {
        **{p: p for p in R.PARTS},
        "left front door": "driver front door", "left rear door": "driver rear door",
        "right front door": "passenger front door", "right rear door": "passenger rear door",
        "left fender": "driver-side fender", "right fender": "passenger-side fender",
        "left quarter panel": "driver-side quarter", "right quarter panel": "passenger-side quarter",
        "left mirror": "driver mirror", "right mirror": "passenger mirror",
        "left rocker panel": "driver rocker", "right rocker panel": "passenger rocker",
    },
}


@dataclass
class Line:
    no: int
    op: str
    part_id: str
    part: str
    part_type: str | None
    price: float | None
    labor_type: str
    hours: float
    rate: float
    label: str = "ok"

    def public(self) -> dict:
        code = R.part_code(self.part_id) if self.op == "Replace" else None
        d = {"line": self.no, "op": self.op, "part": self.part, "part_code": code, "part_type": self.part_type,
             "price": self.price, "labor_type": self.labor_type, "hours": self.hours, "rate": self.rate}
        return {k: v for k, v in d.items() if v is not None}


def _name(pool: str, part_id: str, rng: random.Random, avoid: str | None = None) -> str:
    names = POOLS[pool]["name"].get(part_id)
    if not names:
        base = PANEL_WORDS[pool][part_id]
        names = [base[0].upper() + base[1:], base.upper()] if pool == "eval" else [base[0].upper() + base[1:], base.title()]
    choices = [n for n in names if n != avoid] or names
    return rng.choice(choices)


def _zones_text(pool: str, zones: list[str], rng: random.Random) -> str:
    bits = [rng.choice(POOLS[pool]["zone"][z]) for z in zones]
    return " and ".join(bits)


def _strict_parts(zones: list[str]) -> list[str]:
    """Parts whose every zone was damaged."""
    zs = set(zones)
    return [p for p, (pz, _, _) in R.PARTS.items() if set(pz) <= zs]


def make_estimate(pool: str, cid: str, rng: random.Random, plan: dict) -> dict:
    make, model = rng.choice(VEHICLES)
    year = plan.get("year") or rng.randint(2013, 2026)
    age = R.TODAY_MODEL_YEAR - year
    state = plan.get("state") or rng.choice(STATES)
    caps = R.RATE_CAPS[state]
    primary = plan.get("zone") or rng.choice(["front", "rear", "left", "right"])
    zones = [primary]
    if primary in ("front", "rear") and rng.random() < 0.3:
        zones.append(rng.choice(["left", "right"]))
    story = rng.choice(POOLS[pool]["story"][primary])
    desc = rng.choice(POOLS[pool]["frame"]).format(story=story, zones=_zones_text(pool, zones, rng))

    candidates = _strict_parts(zones)
    k = min(len(candidates), rng.randint(2, 4))
    damaged = rng.sample(candidates, k)
    force_replace = None
    if "oem_not_allowed" in plan.get("inject", []):  # make sure a part the guideline covers is replaced
        am_parts = [p for p in candidates if p in R.AFTERMARKET_PARTS]
        force_replace = next((p for p in damaged if p in am_parts), None) or rng.choice(am_parts)
        if force_replace not in damaged:
            damaged[0] = force_replace
    lines: list[Line] = []

    def add(op, part_id, *, part_type=None, price=None, labor_type="body", hours=None, rate=None, label="ok", name=None):
        ln = Line(len(lines) + 1, op, part_id, name or _name(pool, part_id, rng), part_type, price, labor_type,
                  hours if hours is not None else round(rng.uniform(0.6, 3.2), 1),
                  rate if rate is not None else round(caps[labor_type] - rng.choice([0, 2, 4, 6, 8]), 0), label)
        lines.append(ln)
        return ln

    def replace(part_id, label="ok"):
        _, oem, am = R.PARTS[part_id]
        use_am = am is not None and part_id in R.AFTERMARKET_PARTS and age >= R.AFTERMARKET_AGE
        lo, hi = am if use_am else oem
        price = float(rng.randint(lo, hi))
        lt = "mechanical" if part_id in STRUCTURAL else "body"
        add("Replace", part_id, part_type="Aftermarket" if use_am else "OEM", price=price, labor_type=lt, label=label)
        if part_id in PAINTED:
            add("Refinish", part_id, labor_type="refinish", label=label)

    def repair(part_id, label="ok"):
        add("Repair", part_id, label=label)
        if part_id in PAINTED:
            add("Refinish", part_id, labor_type="refinish", label=label)

    for p in damaged:
        (repair if (p in PAINTED and p != force_replace and rng.random() < 0.35) else replace)(p)

    if rng.random() < 0.45:  # a normal paint blend on a neighbouring panel
        neigh = sorted({n for p in damaged for n in R.ADJACENT.get(p, ())} - set(damaged))
        if neigh:
            add("Blend", rng.choice(neigh), labor_type="refinish", hours=round(rng.uniform(0.8, 1.6), 1))

    notes = []
    if rng.random() < 0.25 and "prior_damage" not in plan.get("inject", []):
        notes.append(rng.choice(POOLS[pool]["noise"]))

    for kind in plan.get("inject", []):
        if kind == "unrelated_damage":
            far = [p for p in R.PARTS if not set(R.PARTS[p][0]) & set(zones) and p not in damaged
                   and not any(p in R.ADJACENT.get(d, ()) for d in damaged)]
            (replace if rng.random() < 0.5 else repair)(rng.choice(far), "unrelated_damage")
        elif kind == "prior_damage":
            pool_parts = [p for p in R.PARTS if p in PAINTED and p not in damaged and not any(p in R.ADJACENT.get(d, ()) for d in damaged)]
            panel = rng.choice(pool_parts)
            notes.append(rng.choice(POOLS[pool]["prior"]).format(panel=PANEL_WORDS[pool][panel]))
            repair(panel, "prior_damage")
        elif kind == "duplicate":
            src = rng.choice([ln for ln in lines if ln.label == "ok" and ln.op in ("Replace", "Repair", "Refinish")])
            dup = add(src.op, src.part_id, part_type=src.part_type, price=src.price, labor_type=src.labor_type,
                      hours=src.hours, rate=src.rate, label="duplicate", name=_name(pool, src.part_id, rng, avoid=src.part))
            dup.part = dup.part if dup.part != src.part else dup.part + " (addl)"
        elif kind == "rate_over_cap":
            ln = rng.choice([ln for ln in lines if ln.label == "ok"])
            ln.rate = float(caps[ln.labor_type] + rng.choice([9, 14, 22, 31]))
            ln.label = "rate_over_cap"
        elif kind == "price_out_of_band":
            opts = [ln for ln in lines if ln.label == "ok" and ln.price]
            if not opts:
                continue
            ln = rng.choice(opts)
            lo, hi = R.PARTS[ln.part_id][2] if ln.part_type == "Aftermarket" else R.PARTS[ln.part_id][1]
            ln.price = float(round(hi * rng.uniform(1.25, 1.7)))
            ln.label = "price_out_of_band"
        elif kind == "oem_not_allowed":
            opts = [ln for ln in lines if ln.label == "ok" and ln.part_type == "Aftermarket"]
            if opts:
                ln = rng.choice(opts)
                lo, hi = R.PARTS[ln.part_id][1]
                ln.part_type, ln.price, ln.label = "OEM", float(rng.randint(lo, hi)), "oem_not_allowed"

    order = list(range(len(lines)))
    first = [i for i in order if lines[i].label != "duplicate"]
    dups = [i for i in order if lines[i].label == "duplicate"]
    rng.shuffle(first)
    final = first[:]
    for d in dups:  # a duplicate always appears after the line it copies
        src_idx = next(i for i in final if lines[i].part_id == lines[d].part_id and lines[i].op == lines[d].op)
        final.insert(rng.randint(final.index(src_idx) + 1, len(final)), d)
    lines = [lines[i] for i in final]
    for i, ln in enumerate(lines, 1):
        ln.no = i

    description = " ".join([desc] + notes)
    est = {
        "id": cid,
        "vehicle": {"year": year, "make": make, "model": model},
        "state": state,
        "description": description,
        "lines": [ln.public() for ln in lines],
    }
    key = {ln.no: {"label": ln.label, "part_id": ln.part_id} for ln in lines}
    return {"estimate": est, "key": key, "zones": zones}


def line_text(est: dict, line: dict) -> str:
    """How one line is shown to the small model: the claim, the line, and the other parts billed."""
    v = est["vehicle"]
    others = "; ".join(f"{o['line']} {o['op']} {o['part']}" for o in est["lines"] if o["line"] != line["line"])
    return (f"Line {line['line']}: {line['op']} {line['part']} | Loss: {est['description']} | "
            f"Vehicle: {v['year']} {v['make']} {v['model']} | Other lines: {others}")
