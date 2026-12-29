"""The 20-entry plan by slate (jobs/entry_plan.py)."""
from collections import Counter

import pytest

import entry_plan as ep


@pytest.mark.parametrize("key,name,n", [
    ("DK-2026-16-main", "t3x4+8", 11), ("DK-2026-16-early", "t3x4+8", 11), ("DK-2026-15-sunmon", "t3x4+8", 11),
    ("DK-2026-16-sunmon", "distinct", 20), ("DK-2026-17-sunmon", "distinct", 20), ("DK-2026-18-sunmon", "t3x4+8", 11), ("", "t3x4+8", 11)])
def test_plan_by_slate(key, name, n):
    assert ep.plan_name(key) == name
    assert ep.entered_n(key) == n


@pytest.mark.parametrize("name", list(ep.PLANS))
def test_fill_order_matches_copies(name):
    """The order blank entries are filled in must enter each lineup exactly as often as the weights say."""
    assert len(ep.order(name)) == 20
    assert Counter(i + 1 for i in ep.order(name)) == Counter(ep.PLANS[name])
