import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "jobs"))
from inactives import stale_sleeper_outs
from common import norm_name, norm_team

def k(n, t): return (norm_name(n), norm_team(t))

def test_clears_only_sleeper_only_outs_that_sleeper_dropped():
    sal = [{"player_id": a, "player_name": n, "team": "MIA", "game_id": "g"} for a, n in
           [("1", "Jalen Tolbert"), ("2", "Still Out"), ("3", "Official Out"), ("4", "Not In Sleeper"), ("5", "Espn Out")]]
    existing = {"1": {"report_status": "Out", "practice_status": None},
                "2": {"report_status": "Out", "practice_status": None},
                "3": {"report_status": "Out", "practice_status": "Did Not Participate In Practice"},
                "4": {"report_status": "Out", "practice_status": None},
                "5": {"report_status": "Out", "practice_status": None}}
    raw = {k("Jalen Tolbert", "MIA"): None, k("Still Out", "MIA"): "IR", k("Official Out", "MIA"): None,
           k("Espn Out", "MIA"): "Questionable"}
    feed = {k("Espn Out", "MIA"): ("Out", "x", "espn")}
    assert stale_sleeper_outs(existing, raw, sal, feed, lambda g: False) == ["1"]
    assert stale_sleeper_outs(existing, raw, sal, feed, lambda g: True) == []
