"""prelock_alerts (Q535): weather / line flags and the value-at-build lookup."""
import datetime as dt

import prelock_alerts as pa
from conftest import run_main


def test_value_at_uses_first_archive_after_build():
    t = dt.datetime(2026, 12, 13, 14, 30, tzinfo=dt.timezone.utc)
    cur = {"total_line": 47.5}
    hist = [{"archived_at": "2026-12-13T13:00:00Z", "total_line": 44.0}, {"archived_at": "2026-12-13T15:00:00Z", "total_line": 45.0},
            {"archived_at": "2026-12-13T16:00:00Z", "total_line": 46.5}]
    assert pa.value_at(cur, hist, t, ("total_line",))["total_line"] == 45.0
    assert pa.value_at(cur, [], t, ("total_line",))["total_line"] == 47.5


def test_game_flags():
    g = {"roof": "outdoors", "forecast_wind": 18, "forecast_gust": 30, "forecast_pop": 70, "total_line": 41.0, "spread_line": -3.0}
    f = pa.game_flags(g, {"total_line": 44.0, "spread_line": -3.5})
    assert any("wind 18" in x for x in f) and any("rain" in x for x in f) and any("total 44 -> 41" in x for x in f)
    assert not any("spread" in x for x in f)
    assert pa.game_flags(dict(g, roof="dome"), {"total_line": 41.0, "spread_line": -3.0}) == []


def test_runs_on_fixture(db, monkeypatch, tmp_path):
    monkeypatch.setattr(pa, "get_client", lambda need_write=False: db.client)
    import inactives_watch
    monkeypatch.setattr(inactives_watch, "get_client", lambda need_write=False: db.client)
    calls = []
    monkeypatch.setattr(pa.subprocess, "run", lambda cmd, **k: calls.append(cmd))
    monkeypatch.setenv("RUNNER_TEMP", str(tmp_path))
    assert run_main("prelock_alerts", ["--now", "2026-09-27T11:00", "--alert", str(tmp_path / "a.md"), "--horizon", "12"], monkeypatch) == 0
