"""How many times each ranked lineup is entered in a $3 20-max room.

t3x4+8 (Alex 12/9): #1-#3 four times each + #4-#11 once. The default for every slate.
distinct (Alex 12/22): #1-#20 once each. Sun-Mon in weeks 16 and 17 of 2026; add weeks to SUNMON_DISTINCT to extend it.
On our projections it returned a little more than t3x4+8 over 34 past Sun-Mon slates, with fewer bad Sundays (research ledger
P43-P48, P58).
"""
import re

T3X4P8 = {1: 4, 2: 4, 3: 4, **{i: 1 for i in range(4, 12)}}
DISTINCT = {i: 1 for i in range(1, 21)}
PLANS = {"t3x4+8": T3X4P8, "distinct": DISTINCT}
SUNMON_DISTINCT = {(2026, 16), (2026, 17)}      # (season, week)


def plan_name(slate_key: str) -> str:
    """The 20-entry plan for a slate key such as DK-2026-16-sunmon."""
    m = re.fullmatch(r"[A-Z]+-(\d{4})-(\d+)-sunmon", slate_key or "")
    return "distinct" if m and (int(m.group(1)), int(m.group(2))) in SUNMON_DISTINCT else "t3x4+8"


def weights(slate_key: str) -> dict:
    """{lineup rank: copies entered}; always 20 entries."""
    return PLANS[plan_name(slate_key)]


def entered_n(slate_key: str) -> int:
    """Lineups #1..#n are entered."""
    return max(weights(slate_key))


def order(name: str) -> list:
    """0-based lineup index for each of the 20 entries, in the order blank entries are filled. t3x4+8 deals #1-#3 in four rounds,
    then #4-#11."""
    return list(range(20)) if name == "distinct" else [0, 1, 2] * 4 + list(range(3, 11))
