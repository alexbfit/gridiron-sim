"""inactives_watch (Q530): flags recorded-lineup players ruled out before their kickoff, alerts without naming them."""
import json
import os

import inactives_watch as iw
from conftest import run_main


def _setup(db, monkeypatch, tmp_path):
    lus = [r for r in db.rows("slate_lineups") if r["contest"] == "gpp"]
    sal = {r["site_player_id"]: r for r in db.rows("slate_salaries")}
    games = {g["game_id"]: g for g in db.rows("games")}
    # a player in an entered lineup (#1-#11) whose game is the late window (ruled out at 11:40 AM, before his kickoff)
    late = lambda p: p in sal and sal[p].get("player_id") and games[sal[p]["game_id"]]["gametime"] >= "16:00" and sal[p]["position"] != "DST"
    L1 = min((r for r in lus if r["idx"] <= 11 and any(late(p) for p in r["player_ids"])), key=lambda r: r["idx"])
    pick = next(sal[p] for p in L1["player_ids"] if p in sal and sal[p].get("player_id") and games[sal[p]["game_id"]]["gametime"] >= "16:00"
                and sal[p]["position"] != "DST")
    db.rows("injury_reports").append({"player_id": pick["player_id"], "season": 2026, "week": 3, "season_type": "REG",
                                      "report_status": "Out", "player_name": pick["player_name"]})
    monkeypatch.setattr(iw, "get_client", lambda need_write=False: db.client)
    calls = []
    monkeypatch.setattr(iw.subprocess, "run", lambda cmd, **k: calls.append((cmd, json.load(open(cmd[cmd.index("--details-file") + 1]))
                                                                             if "--details-file" in cmd else None)))
    monkeypatch.setenv("RUNNER_TEMP", str(tmp_path))
    return pick, calls


def test_flags_entered_player_and_alert_has_no_names(db, monkeypatch, tmp_path):
    pick, calls = _setup(db, monkeypatch, tmp_path)
    alert = tmp_path / "alert.md"
    rc = run_main("inactives_watch", ["--now", "2026-09-27T11:40", "--no-refresh", "--no-suggest", "--alert", str(alert), "--horizon", "12"], monkeypatch)
    assert rc == 0
    logged = [d for cmd, d in calls if d]
    assert len(logged) == 1
    ev = logged[0]["events"]
    me = [e for e in ev if e["site_player_id"] == pick["site_player_id"]]
    assert me and me[0]["status"] == "Out" and me[0]["entered"] == "yes" and "#" in me[0]["lineups"]
    text = alert.read_text()
    assert "ENTERED" in text and pick["player_name"] not in text


def test_no_event_after_kickoff(db, monkeypatch, tmp_path):
    pick, calls = _setup(db, monkeypatch, tmp_path)
    run_main("inactives_watch", ["--now", "2026-09-27T16:30", "--no-refresh", "--no-suggest", "--horizon", "12"], monkeypatch)
    for cmd, d in calls:
        if d:
            assert all(e["site_player_id"] != pick["site_player_id"] for e in d["events"])


def test_new_events_dedup_and_upgrade():
    found = [{"slate_key": "K", "site_player_id": "1", "status": "Out"}, {"slate_key": "K", "site_player_id": "2", "status": "Doubtful"}]
    seen = {("K", "1", "Out"), ("K", "2", "Questionable")}
    assert [e["site_player_id"] for e in iw.new_events(found, seen)] == ["2"]
    assert iw.bad_status("IR", None) == "Out" and iw.bad_status("", "Doubtful") == "Doubtful" and iw.bad_status("", "Questionable") is None
