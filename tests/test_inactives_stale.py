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


def _run(db, monkeypatch, tag, as_day):
    """inactives.main() for the fixture slate with one officially Questionable player whom Sleeper tags `tag`."""
    import datetime as dt
    import inactives as ia
    from common import norm_name, norm_team
    monkeypatch.setenv("SUPABASE_SERVICE_ROLE_KEY", "test")
    slate = db.rows("slates")[0]
    p = next(r for r in db.rows("slate_salaries") if r["slate_id"] == slate["slate_id"] and r["position"] == "WR" and r.get("player_id") and r.get("game_id"))
    g = next(g for g in db.rows("games") if g["game_id"] == p["game_id"])
    row = {"player_id": p["player_id"], "season": slate["season"], "week": slate["week"], "season_type": "REG", "team": p["team"], "position": "WR",
           "player_name": p["player_name"], "report_status": "Questionable", "practice_status": "Limited Participation in Practice", "primary_injury": "Groin"}
    db.tables["injury_reports"] = [row]
    monkeypatch.setattr(ia, "get_client", lambda need_write=False: db.client)
    monkeypatch.setattr(ia, "sleeper_statuses", lambda *a, **k: {(norm_name(p["player_name"]), norm_team(p["team"])): ("Out", "Groin", f"sleeper:{tag}")})
    day = dt.date.fromisoformat(g["gameday"]) + dt.timedelta(days=as_day)
    from conftest import run_main
    run_main("inactives", ["--slate-key", slate["slate_key"], "--as-of", f"{day}T08:00"], monkeypatch)
    return db.rows("injury_reports")[-1]["report_status"]        # the fake database appends on upsert


def test_ir_player_who_is_questionable_waits_for_game_day(db, monkeypatch):
    """2026 wk 15: Willis and Robinson (IR, officially Questionable) were activated the day before the game and played."""
    assert _run(db, monkeypatch, "IR", -1) == "Questionable"     # the day before: he can still be activated
    assert _run(db, monkeypatch, "IR", 0) == "Out"               # game day and still on IR: he was not
    assert _run(db, monkeypatch, "Out", -1) == "Out"             # a plain Out is news, not a standing tag
