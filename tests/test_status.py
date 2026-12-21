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
    """Default (lift off): the tagged player's sit-outs stay; his played draws average the outside number."""
    x = np.r_[np.zeros(32), np.full(68, 10.0)].astype(np.float32)
    r = {"site_player_id": "a", "mean": float(x.mean()), "components": {"play": 0.68}}
    m = {"a": x.copy()}
    bl.apply_ext([r], m, {"a": {"mean": 15.0}}, 1.0)
    assert abs(float((m["a"] > 0).mean()) - 0.68) < 1e-6 and abs(float(m["a"][m["a"] > 0].mean()) - 15.0) < 1e-4
    assert abs(r["mean"] - 15.0 * 0.68) < 1e-4


def test_book_lift_when_on(monkeypatch):
    monkeypatch.setattr(bl, "BOOK_PLAY", 0.90)
    x = np.r_[np.zeros(32), np.full(68, 10.0)].astype(np.float32)          # sat in 32% of sims, 10 when he plays
    rows = [{"site_player_id": "a", "mean": float(x.mean()), "components": {"play": 0.68}},
            {"site_player_id": "b", "mean": 10.0},
            {"site_player_id": "d", "mean": float(np.r_[np.zeros(98), np.full(2, 10.0)].mean()), "components": {"play": 0.02}}]
    m = {"a": x.copy(), "b": np.full(100, 10.0, np.float32), "d": np.r_[np.zeros(98), np.full(2, 10.0)].astype(np.float32)}
    bl.apply_ext(rows, m, {"a": {"mean": 15.0}, "b": {"mean": 15.0}, "d": {"mean": 15.0}}, 1.0)
    # a Questionable player with a book number plays BOOK_PLAY (90%) of the sims, and his played draws average the number
    assert abs(float((m["a"] > 0).mean()) - bl.BOOK_PLAY) < 1e-6
    assert abs(float(m["a"][m["a"] > 0].mean()) - 15.0) < 1e-4
    assert abs(rows[0]["mean"] - 15.0 * bl.BOOK_PLAY) < 1e-4 and abs(rows[1]["mean"] - 15.0) < 1e-4
    # a Doubtful player keeps his 2% (no lift; at a ~0 sim mean he is left alone, as before)
    assert abs(float((m["d"] > 0).mean()) - 0.02) < 1e-6


def test_lift_is_deterministic(monkeypatch):
    monkeypatch.setattr(bl, "BOOK_PLAY", 0.90)
    x = np.r_[np.zeros(320), np.linspace(1, 30, 680)].astype(np.float32)
    outs = []
    for _ in range(2):
        r = {"site_player_id": "777", "mean": float(x.mean()), "components": {"play": 0.68}}
        m = {"777": x.copy()}
        bl.lift_play(r, m, 12.0)
        outs.append(m["777"])
    assert np.array_equal(outs[0], outs[1])


# --- 12/21 audit: DraftKings' "Q" must not hide an official "Out"
def test_builder_takes_the_more_severe_tag_like_the_sim():
    inv = {v: k for k, v in bl.INJ_MAP.items()}
    for site in (None, "", "Q", "D", "O", "OUT", "IR"):
        for rep in (None, "Q", "D", "OUT"):
            word = inv.get(rep)
            assert bl.eff_status({"status": site, "injury_report": word}) == sim.eff_status(site, word), (site, rep)
    assert bl.eff_status({"status": "Q", "injury_report": "Out"}) in bl.OUT_STATUSES


def test_a_ruled_out_player_stays_at_zero_under_props():
    """Malik Willis, Sun-Mon wk 15: DK 'Q', officially Out, sim 0, a stale 13.1-point props number."""
    r = {"site_player_id": "a", "mean": 0.0, "status": "Q", "injury_report": "Out", "props": 13.1, "components": {"play": 0.0}}
    assert bl.play_used(r) == 0.0 and bl.play_used({"components": {}}) == 1.0
    bl.apply_props([r], {"a": np.zeros(10, np.float32)}, 0.85)
    assert r["mean"] == 0.0
