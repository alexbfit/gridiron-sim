import sys
from collections import Counter
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "jobs"))
import strategy_menu as sm  # noqa: E402

QBS = ["A"] * 18 + ["B"] * 12 + ["C"] * 8 + ["D"] * 6 + ["E"] * 6


def test_allin_is_the_live_plan():
    assert sm.fill(QBS, 20, *sm.STRATEGIES[1]["pa"])[0] == [1] * 4 + [2] * 4 + [3] * 4 + list(range(4, 12))
    assert sm.fill(QBS, 12, *sm.STRATEGIES[1]["flea"])[0] == [1, 1, 2, 2, 3, 3, 4, 5, 6, 7, 8, 9]


def test_caps_and_copies():
    for num, room, cap in ((2, "pa", 10), (2, "flea", 6), (4, "pa", 4), (4, "flea", 3)):
        ranks, used = sm.fill(QBS, sm.ROOMS[room], *sm.STRATEGIES[num][room])
        assert len(ranks) == sm.ROOMS[room] and used == cap
        assert max(Counter(QBS[r - 1] for r in ranks).values()) <= cap
    assert sm.fill(QBS, 20, *sm.STRATEGIES[3]["pa"])[0] == list(range(1, 21))
    assert len(set(sm.fill(QBS, 20, *sm.STRATEGIES[4]["pa"])[0])) == 20


def test_cap_rises_only_when_needed_and_short_pool_fails():
    ranks, used = sm.fill(["A"] * 20 + ["B"] * 20, 20, [], 4)
    assert used == 10 and len(ranks) == 20
    with pytest.raises(ValueError):
        sm.fill(["A"] * 5, 20, [], 4)
