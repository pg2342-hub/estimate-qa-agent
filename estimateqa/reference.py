"""The carrier's review playbook. Every number here is invented for this build.

A real carrier keeps the same kinds of tables: prevailing labor rates by state, an
expected price range per part, and a rule for when certified aftermarket parts are
required. The agent never sees a number that is not in this file or on the estimate.
"""

from __future__ import annotations

TODAY_MODEL_YEAR = 2027  # estimates are dated December 2026, so 2027 models are new

# Highest hourly rate the carrier pays without a supervisor's sign-off (invented).
RATE_CAPS = {
    "CA": {"body": 78, "refinish": 78, "mechanical": 145},
    "TX": {"body": 62, "refinish": 62, "mechanical": 118},
    "IL": {"body": 70, "refinish": 70, "mechanical": 130},
}

# Parts where a certified aftermarket version must be used once the vehicle is
# AFTERMARKET_AGE model years old or older (invented guideline).
AFTERMARKET_AGE = 4
AFTERMARKET_PARTS = {
    "front bumper cover", "rear bumper cover", "grille", "left headlamp", "right headlamp",
    "left tail lamp", "right tail lamp", "left fender", "right fender",
}

# part: (zones it sits in, OEM price band, certified aftermarket price band). Invented.
PARTS: dict[str, tuple[tuple[str, ...], tuple[int, int], tuple[int, int] | None]] = {
    "front bumper cover": (("front",), (380, 720), (160, 340)),
    "front bumper reinforcement": (("front",), (220, 520), None),
    "grille": (("front",), (180, 460), (70, 190)),
    "hood": (("front",), (520, 1150), None),
    "left headlamp": (("front", "left"), (310, 980), (140, 420)),
    "right headlamp": (("front", "right"), (310, 980), (140, 420)),
    "radiator support": (("front",), (260, 690), None),
    "left fender": (("front", "left"), (240, 560), (110, 260)),
    "right fender": (("front", "right"), (240, 560), (110, 260)),
    "rear bumper cover": (("rear",), (360, 690), (150, 320)),
    "rear bumper reinforcement": (("rear",), (210, 480), None),
    "trunk lid": (("rear",), (540, 1240), None),
    "left tail lamp": (("rear", "left"), (160, 520), (70, 230)),
    "right tail lamp": (("rear", "right"), (160, 520), (70, 230)),
    "rear body panel": (("rear",), (280, 640), None),
    "left quarter panel": (("rear", "left"), (480, 1100), None),
    "right quarter panel": (("rear", "right"), (480, 1100), None),
    "left front door": (("left",), (620, 1380), None),
    "left rear door": (("left",), (600, 1320), None),
    "left mirror": (("left",), (170, 520), None),
    "left rocker panel": (("left",), (190, 430), None),
    "right front door": (("right",), (620, 1380), None),
    "right rear door": (("right",), (600, 1320), None),
    "right mirror": (("right",), (170, 520), None),
    "right rocker panel": (("right",), (190, 430), None),
}

# Panels next to each other; blending paint into a neighbour of a damaged panel is normal.
ADJACENT = {
    "left fender": {"left front door", "hood", "front bumper cover"},
    "right fender": {"right front door", "hood", "front bumper cover"},
    "left front door": {"left fender", "left rear door"},
    "left rear door": {"left front door", "left quarter panel"},
    "right front door": {"right fender", "right rear door"},
    "right rear door": {"right front door", "right quarter panel"},
    "left quarter panel": {"left rear door", "trunk lid", "rear bumper cover"},
    "right quarter panel": {"right rear door", "trunk lid", "rear bumper cover"},
    "hood": {"left fender", "right fender"},
    "trunk lid": {"left quarter panel", "right quarter panel"},
    "front bumper cover": {"left fender", "right fender"},
    "rear bumper cover": {"left quarter panel", "right quarter panel"},
}

def part_code(part_id: str) -> str:
    """Catalog code printed on Replace lines, as an estimating system prints a part number."""
    return "".join(w[0] for w in part_id.split()).upper() + "-" + str(sorted(PARTS).index(part_id) + 101)


CODE_TO_PART = {part_code(p): p for p in PARTS}

JUDGMENT_LABELS = ("ok", "unrelated_damage", "prior_damage", "duplicate")
RULE_LABELS = ("rate_over_cap", "price_out_of_band", "oem_not_allowed")
LABELS = JUDGMENT_LABELS + RULE_LABELS

LABEL_TEXT = {
    "ok": "pay as written",
    "unrelated_damage": "part is outside the damage this loss describes",
    "prior_damage": "damage that predates this loss",
    "duplicate": "same work billed twice",
    "rate_over_cap": "labor rate above the state cap",
    "price_out_of_band": "part price above the expected range",
    "oem_not_allowed": "OEM part where certified aftermarket is required",
}


def playbook_text() -> str:
    """The review rules as the model reads them."""
    caps = "; ".join(f"{s}: body ${c['body']}/h, refinish ${c['refinish']}/h, mechanical ${c['mechanical']}/h" for s, c in RATE_CAPS.items())
    return (
        "Carrier estimate review playbook.\n"
        f"1. Labor rate caps by state: {caps}.\n"
        "2. Each part has an expected price range; code checks prices.\n"
        f"3. Vehicles {AFTERMARKET_AGE}+ model years old must use certified aftermarket for: {', '.join(sorted(AFTERMARKET_PARTS))}; code checks this.\n"
        "4. Pay only for damage this loss caused. A line on a panel the loss description does not place in the damaged area is unrelated damage, "
        "except a paint blend on a panel next to a damaged panel, which is normal.\n"
        "5. If the description or photo notes say damage on a panel was already there before this loss, any line on that panel is prior damage.\n"
        "6. The same operation on the same part billed twice, even with different wording, is a duplicate; flag the second one."
    )
