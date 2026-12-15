"""pool_watch (Q549): new board players, entered-player status flips, starters without a projection; counts-only alert."""
import json

import pool_watch as pw
from conftest import run_main


def _setup(db, monkeypatch, tmp_path):
    sal = list(db.rows("slate_salaries"))
    lus = [r for r in db.rows("slate_lineups") if r["contest"] == "gpp" and r["idx"] <= 11]
    games = {g["game_id"]: g for g in db.rows("games")}
    late = lambda r: games[r["game_id"]]["gametime"] >= "16:00" and r["position"] != "DST"
    byid = {r["site_player_id"]: r for r in sal}
    mine = next(byid[p] for L in sorted(lus, key=lambda L: L["idx"]) for p in L["player_ids"] if p in byid and late(byid[p]))
    other = next(r for r in sal if late(r) and r["position"] == "WR" and r["site_player_id"] != mine["site_player_id"])
    board = {pw.key(r["player_name"], r["team"]): {"name": r["player_name"], "team": r["team"], "position": r["position"],
                                                    "salary": r["salary"], "status": ""} for r in sal}
    board[pw.key(mine["player_name"], mine["team"])]["status"] = "O"
    board[pw.key("Joe Elevated", other["team"])] = {"name": "Joe Elevated", "team": other["team"], "position": "WR", "salary": 3000, "status": ""}
    feed = {"1": {"full_name": other["player_name"], "team": other["team"], "position": "WR", "depth_chart_position": "LWR",
                  "depth_chart_order": 1, "injury_status": None},
            "2": {"full_name": "Missing Starter", "team": other["team"], "position": "RB", "depth_chart_position": "RB",
                  "depth_chart_order": 1, "injury_status": None}}
    for r in db.rows("slate_projections"):
        if r["site_player_id"] == other["site_player_id"]:
            r["mean"] = 0.5
    monkeypatch.setattr(pw, "get_client", lambda need_write=False: db.client)
    monkeypatch.setattr(pw, "draft_group", lambda *a: 1)
    monkeypatch.setattr(pw, "dk_board", lambda dg: board)
    monkeypatch.setattr(pw, "iw_get_json", lambda url: feed)
    import fetch_dk_salaries
    monkeypatch.setattr(fetch_dk_salaries, "list_groups", lambda *a, **k: [{"id": 1}])
    calls = []
    monkeypatch.setattr(pw.subprocess, "run", lambda cmd, **k: calls.append(json.load(open(cmd[cmd.index("--details-file") + 1]))
                                                                            if "--details-file" in cmd else None))
    monkeypatch.setenv("RUNNER_TEMP", str(tmp_path))
    return mine, other, calls


def test_three_kinds_and_alert_has_no_names(db, monkeypatch, tmp_path):
    mine, other, calls = _setup(db, monkeypatch, tmp_path)
    alert = tmp_path / "alert.md"
    assert run_main("pool_watch", ["--no-refresh", "--now", "2026-09-27T09:00", "--alert", str(alert), "--horizon", "12"], monkeypatch) == 0
    ev = [e for d in calls if d for e in d["events"]]
    kinds = {(e["kind"], e["player"]) for e in ev}
    assert ("new_player", "Joe Elevated") in kinds
    assert ("status_flip", mine["player_name"]) in kinds
    assert ("starter_no_proj", other["player_name"]) in kinds and ("starter_no_proj", "Missing Starter") in kinds
    text = alert.read_text()
    assert "ENTERED" in text and mine["player_name"] not in text and "Joe Elevated" not in text


def test_dedup_and_after_kickoff(db, monkeypatch, tmp_path):
    mine, other, calls = _setup(db, monkeypatch, tmp_path)
    run_main("pool_watch", ["--no-refresh", "--now", "2026-09-27T16:45", "--horizon", "12"], monkeypatch)
    ev = [e for d in calls if d for e in d["events"]]
    assert not [e for e in ev if e["team"] in (mine["team"], other["team"])]       # their games have kicked off
    found = [{"slate_key": "K", "kind": "new_player", "pid": "a|NE", "status": ""}]
    assert pw.new_events(found, {("K", "new_player", "a|NE", "")}) == []


def test_starters_from_feed():
    feed = {"1": {"full_name": "A", "team": "NE", "position": "WR", "depth_chart_position": "SWR", "depth_chart_order": 1},
            "2": {"full_name": "B", "team": "NE", "position": "WR", "depth_chart_position": "LWR", "depth_chart_order": 4},
            "5": {"full_name": "E", "team": "NE", "position": "WR", "depth_chart_position": "RWR", "depth_chart_order": 3},
            "6": {"full_name": "F", "team": "NE", "position": "TE", "depth_chart_position": "TE", "depth_chart_order": 1, "status": "Inactive"},
            "3": {"full_name": "C", "team": "NE", "position": "QB", "depth_chart_position": "QB", "depth_chart_order": 1},
            "4": {"full_name": "D", "team": "KC", "position": "QB", "depth_chart_position": "QB", "depth_chart_order": 1}}
    assert sorted(s["name"] for s in pw.starters_from_feed(feed, {"NE"})) == ["A", "C", "E"]
