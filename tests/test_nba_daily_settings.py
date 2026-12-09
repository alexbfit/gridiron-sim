import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "jobs"))
from sports.nba_daily import DEFAULTS, slate_settings  # noqa: E402


def test_small_slate_uses_mean_no_cap():
    assert slate_settings(3, "", None) == ("mean", 1.0)
    assert slate_settings(4, "", None) == ("mean", 1.0)


def test_big_slate_keeps_defaults():
    assert slate_settings(5, "", None) == (DEFAULTS["rank"], DEFAULTS["max_exp"])
    assert slate_settings(0, "", None) == (DEFAULTS["rank"], DEFAULTS["max_exp"])   # unknown game count


def test_explicit_values_win_and_switch_off():
    assert slate_settings(3, "p98", 0.35) == ("p98", 0.35)
    assert slate_settings(3, "", None, small_games=0) == (DEFAULTS["rank"], DEFAULTS["max_exp"])
