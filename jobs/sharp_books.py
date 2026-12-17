"""Which books the Odds API player-props pulls ask for, and which are saved but kept out of projection medians.

Books are requested by name instead of regions=us. The cost is the same (each group of up to 10 named books counts as
one region), but it adds the sharp books Pinnacle and Circa (dropping LowVig, MyBookie and BetUS, which post almost no
props). The sharp books are kept in the raw pulls for the sharp-blend test (thread "Test a sharp-book props blend") and
left OUT of the projection medians until that test passes held out. SHARP_BOOKS_IN_MEDIAN=1 includes them.
"""
from __future__ import annotations

import os

PROPS_BOOKS = "draftkings,fanduel,betmgm,williamhill_us,fanatics,betrivers,bovada,betonlineag,pinnacle,circasports"
SHADOW_BOOKS = frozenset({"pinnacle", "circasports"})


def shadow_out(book) -> bool:
    """True when this book's lines are kept out of the medians (saved raw only)."""
    return book in SHADOW_BOOKS and os.environ.get("SHARP_BOOKS_IN_MEDIAN", "") != "1"
