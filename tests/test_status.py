"""IR tag vs this week's official report (DK's IR tag is set at the early-week salary import)."""
import build_lineups as bl
import simulate as sim


def test_ir_with_questionable_report_is_active_q():
    assert sim.eff_status("IR", "Questionable") == "Q"
    assert bl.eff_status({"status": "IR", "injury_report": "Questionable"}) == "Q"


def test_other_tags_unchanged():
    assert sim.eff_status("IR", None) == "IR"
    assert sim.eff_status("IR", "Out") == "IR"
    assert sim.eff_status("O", "Questionable") == "O"
    assert sim.eff_status("Q", "Out") == "OUT"
    assert bl.eff_status({"status": "IR", "injury_report": "Doubtful"}) == "IR"
    assert bl.eff_status({"status": None, "injury_report": "Out"}) == "OUT"
    assert bl.eff_status({"status": "Q", "injury_report": None}) == "Q"


# --- play chances (12/11): data-fit Questionable / Doubtful odds, DK's stale Q, props stay "if he plays"
import datetime as dt
import numpy as np


def test_play_prob_by_tag_and_practice():
    assert sim.play_prob("D") == 0.02 and sim.play_prob("OUT") == 0.0 and sim.play_prob("") == 1.0
    assert sim.play_prob("Q") == 0.70
    assert sim.play_prob("Q", "Full Participation in Practice") == 0.91
    assert sim.play_prob("Q", "Limited Participation in Practice") == 0.68
    assert sim.play_prob("Q", "Did Not Participate In Practice") == 0.53
    assert sim.play_prob("D", "Full Participation in Practice") == 0.02     # practice only refines Questionable


def test_cleared_only_when_final_report_has_no_status():
    et = sim.ZoneInfo("America/New_York")
    g = {"gameday": "2026-12-13", "gametime": "13:00"}
    sat = dt.datetime(2026, 12, 12, 18, 30, tzinfo=et)
    thu = dt.datetime(2026, 12, 10, 18, 30, tzinfo=et)
    lim = {"status": None, "practice": "Limited Participation in Practice"}
    assert sim.cleared("Q", lim, g, sat)
    assert not sim.cleared("Q", lim, g, thu)                                   # Friday report not out yet
    assert not sim.cleared("Q", {"status": "Questionable", "practice": "Full Participation in Practice"}, g, sat)
    assert not sim.cleared("Q", {"status": None, "practice": "Did Not Participate In Practice"}, g, sat)
    assert not sim.cleared("D", lim, g, sat) and not sim.cleared("Q", None, g, sat)


def test_outside_mean_is_if_he_plays():
    x = np.r_[np.zeros(32), np.full(68, 10.0)].astype(np.float32)          # sat in 32% of sims, 10 when he plays
    rows = [{"site_player_id": "a", "mean": float(x.mean()), "components": {"play": 0.68}},
            {"site_player_id": "b", "mean": 10.0}]
    m = {"a": x.copy(), "b": np.full(100, 10.0, np.float32)}
    bl.apply_ext(rows, m, {"a": {"mean": 15.0}, "b": {"mean": 15.0}}, 1.0)
    assert abs(float(m["a"][m["a"] > 0].mean()) - 15.0) < 1e-4                # played draws = the outside number
    assert abs(rows[0]["mean"] - 15.0 * 0.68) < 1e-4 and abs(rows[1]["mean"] - 15.0) < 1e-4
