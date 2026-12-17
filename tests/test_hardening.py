"""Audit 12/17 hardening: paged reads retry, weather pairs blocks with stadiums, Kalshi date parsing, slate import only from main."""
import datetime as dt
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "jobs"))


class _Q:
    """Stand-in for a PostgREST query: fails `fail` times, then serves `rows` in pages."""
    def __init__(self, rows, fail):
        self.rows, self.fail, self.calls, self.lo, self.hi = rows, fail, 0, 0, 0

    def order(self, col):
        return self

    def range(self, lo, hi):
        self.lo, self.hi = lo, hi
        return self

    def execute(self):
        self.calls += 1
        if self.fail > 0:
            self.fail -= 1
            raise RuntimeError("canceling statement due to statement timeout")
        return type("R", (), {"data": self.rows[self.lo:self.hi + 1]})()


def test_paged_read_retries_a_timeout_and_keeps_every_row(monkeypatch):
    import common
    monkeypatch.setattr(common, "_sleep", lambda s: None)
    q = _Q([{"id": i} for i in range(2500)], fail=2)
    assert [r["id"] for r in common.fetch_all(q)] == list(range(2500))
    q = _Q([{"id": 1}], fail=3)                       # still failing after the retries: the error is raised, not hidden
    with pytest.raises(RuntimeError):
        common.fetch_all(q)
    assert q.calls == common.FETCH_TRIES


def _hourly(temp):
    return {"hourly": {"time": ["2026-12-20T18:00", "2026-12-20T19:00"], "temperature_2m": [temp, temp], "precipitation": [0, 0],
                       "precipitation_probability": [0, 0], "wind_speed_10m": [5, 5], "wind_gusts_10m": [9, 9]}}


class _Tbl:
    def __init__(self, db):
        self.db, self.upd = db, None

    def select(self, *a):
        return self

    def gte(self, *a):
        return self

    lte = is_ = order = gte

    def range(self, lo, hi):
        return self

    def update(self, row):
        self.upd = row
        return self

    def eq(self, col, val):
        self.db.writes[val] = self.upd
        return self

    def execute(self):
        return type("R", (), {"data": self.db.games})()


class _DB:
    def __init__(self, games):
        self.games, self.writes = games, {}

    def table(self, name):
        return _Tbl(self)


def _games():
    g = lambda gid, home: {"game_id": gid, "home_team": home, "away_team": "DAL", "gameday": "2026-12-20", "gametime": "13:00",
                           "roof": "outdoors", "stadium": "", "total_line": 44}
    return [g("A_NYG", "NYG"), g("B_NYJ", "NYJ"), g("C_BUF", "BUF")]       # Giants and Jets share one stadium


def test_weather_two_games_at_one_stadium_do_not_shift_the_rest(monkeypatch):
    import weather
    db = _DB(_games())
    monkeypatch.setattr(weather, "get_client", lambda need_write=False: db)
    asked = []

    def fake(points, d0, d1):
        asked.append(points)
        return [_hourly(40.0 if p == weather.STADIUMS["NYG"] else 15.0) for p in points]

    monkeypatch.setattr(weather, "fetch_hourly", fake)
    monkeypatch.setattr(sys, "argv", ["weather.py"])
    weather.main()
    assert len(asked[0]) == 2                                             # each stadium asked once
    assert db.writes["A_NYG"]["forecast_temp"] == 40.0 and db.writes["B_NYJ"]["forecast_temp"] == 40.0
    assert db.writes["C_BUF"]["forecast_temp"] == 15.0                    # Buffalo gets Buffalo's weather


def test_weather_writes_nothing_when_the_reply_is_short(monkeypatch, capsys):
    import weather
    db = _DB(_games())
    monkeypatch.setattr(weather, "get_client", lambda need_write=False: db)
    monkeypatch.setattr(weather, "fetch_hourly", lambda points, d0, d1: [_hourly(40.0)])
    monkeypatch.setattr(sys, "argv", ["weather.py"])
    weather.main()
    assert db.writes == {} and "nothing written" in capsys.readouterr().out


def test_kalshi_event_date_ignores_a_non_date():
    import kalshi
    assert kalshi.event_date("KXNFLTD-26DEC21NEKC") == dt.date(2026, 12, 21)
    assert kalshi.event_date("KXNFLTD-26ABC21NEKC") is None
    assert kalshi.event_date("KXNFLTD-26DEC41NEKC") is None


def test_slate_import_runs_only_from_main():
    import re
    text = (ROOT / ".github/workflows/slate-pipeline.yml").read_text()
    push = text[text.index("  push:"):text.index("  workflow_dispatch:")]
    assert re.search(r"^\s+branches: \[main\]", push, re.M)
