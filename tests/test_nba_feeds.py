import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "jobs"))
from sports import nba_feeds as F  # noqa: E402

LU = {"games": [{"gameId": "001", "homeTeam": {"teamAbbreviation": "CLE", "players": [
    {"personId": 1, "playerName": "A", "lineupStatus": "Expected", "rosterStatus": "Active", "position": "PG", "timestamp": "t1"},
    {"personId": 2, "playerName": "B", "lineupStatus": "Expected", "rosterStatus": "Inactive", "position": "", "timestamp": "t1"}]},
    "awayTeam": {"teamAbbreviation": "BOS", "players": []}}]}
SB = {"events": [{"id": "9", "status": {"type": {"state": "pre"}}}, {"id": "8", "status": {"type": {"state": "post"}}}]}
SUM = {"boxscore": {"players": [{"team": {"abbreviation": "CLE"}, "statistics": [{"athletes": [
    {"athlete": {"id": 11, "displayName": "A"}, "starter": True}]}]}]}}


def fake(lu):
    def f(url, headers=None):
        if "daily_lineups" in url:
            return lu
        if "scoreboard" in url:
            return SB
        assert "event=9" in url
        return SUM
    return f


def test_parse_and_changes_only(tmp_path):
    day = dt.date(2026, 12, 16)
    assert F.run(day, tmp_path, fetch=fake(LU), log=lambda *_: None) == 3
    assert F.run(day, tmp_path, fetch=fake(LU), log=lambda *_: None) == 0       # nothing changed
    lu2 = {"games": [dict(LU["games"][0])]}
    lu2["games"][0]["homeTeam"] = {"teamAbbreviation": "CLE", "players": [dict(LU["games"][0]["homeTeam"]["players"][0], lineupStatus="Confirmed")]}
    assert F.run(day, tmp_path, fetch=fake(lu2), log=lambda *_: None) == 1
    rows = (tmp_path / "feeds_log.csv").read_text().splitlines()
    assert rows[0].startswith("at,source") and len(rows) == 5
    assert ",nba_lineups,001,CLE,B,2,Expected,Inactive,0,t1" in rows[2]


def test_sources_fail_quietly(tmp_path):
    def boom(url, headers=None):
        raise OSError("403")
    assert F.run(dt.date(2026, 12, 16), tmp_path, fetch=boom, log=lambda *_: None) == 0
    assert not (tmp_path / "feeds_log.csv").exists()
