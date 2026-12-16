"""The Sunday sportsbook-props pull: it must not fail silently, pay twice, or damage props that are already stored.

What went wrong before these rules (all from the 2026 run log):
- 10/18, 11/15, 11/22: the 7 AM pull failed, nothing retried it, and the build was only rescued by a manual run.
- 11/15, 11/22: GitHub's late backup run failed its sportsbook pull and replaced the good rows with Kalshi-only rows.
- 11/29: the late backup run pulled again at 2:05 PM ET with --force and stored in-game lines over the 7 AM props.
"""
import datetime as dt
import io
import json
import urllib.error
from pathlib import Path

import pytest

import props
from common import norm_name
from conftest import ROOT, run_main

UTC = dt.timezone.utc
NEED = props.min_book_props(13)           # week-3 fixture: 13 games -> 163


def book_rows(db):
    return [r for r in db.rows("slate_projections") if r["method"] == "props" and "odds" in ((r.get("components") or {}).get("src") or [])]


def as_api(rows):
    """Stored props rows -> what from_api returns: {norm name: (lines, td prob)}."""
    return {norm_name(r["player_name"]): ({"player_" + k: v for k, v in r["components"]["lines"].items()}, r["components"]["td_prob"]) for r in rows}


@pytest.fixture
def sunday(db, monkeypatch):
    """Week 3 on Sunday morning: not kicked off, Kalshi offline, no real waiting, a key in the environment."""
    monkeypatch.setattr(props, "slate_started", lambda client, slate: False)
    monkeypatch.setattr(props.time, "sleep", lambda s: None)
    # "today" = the last 12 h, so rows stamped minutes ago don't land on yesterday when CI runs just after ET midnight
    monkeypatch.setattr(props, "et_midnight", lambda now: now - dt.timedelta(hours=12))
    monkeypatch.setenv("ODDS_API_KEY", "test-key")

    def no_kalshi(p, games):
        no_kalshi.last = set()
        return p
    no_kalshi.last = set()
    monkeypatch.setattr(props, "merge_kalshi", no_kalshi)
    db.full = as_api(book_rows(db))
    db.calls = []
    return db


def stamp(db, when, keep=None):
    """Re-date the stored props rows (and optionally keep only the first `keep`)."""
    rows = [r for r in db.rows("slate_projections") if r["method"] == "props"]
    others = [r for r in db.rows("slate_projections") if r["method"] != "props"]
    rows = rows[:keep] if keep is not None else rows
    for r in rows:
        r["updated_at"] = when.isoformat()
    db.tables["slate_projections"] = others + rows


def api(db, monkeypatch, *results):
    """from_api returns/raises each of `results` in turn (the last one repeats)."""
    seq = list(results)

    def fake(key, games, as_of=None):
        db.calls.append(as_of)
        r = seq.pop(0) if len(seq) > 1 else seq[0]
        fake.failed = []
        if isinstance(r, BaseException):
            raise r
        return r, {}
    fake.failed = []
    monkeypatch.setattr(props, "from_api", fake)


RUN = ["--slate-key", "DK-2026-03-main", "--source", "both"]


# ------------------------------------------------------------------ one request
class _Resp(io.BytesIO):
    headers = {"x-requests-remaining": "900", "x-requests-used": "100"}

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def http_error(code):
    return urllib.error.HTTPError("https://example.invalid", code, "x", {}, None)


def test_request_is_retried_on_a_server_error(monkeypatch):
    seq = [http_error(503), urllib.error.URLError("timed out"), _Resp(json.dumps([{"id": "e1"}]).encode())]
    monkeypatch.setattr(props, "RETRY_WAITS", (0, 0))
    monkeypatch.setattr(props.urllib.request, "urlopen", lambda url, timeout=60: (_ for _ in ()).throw(seq.pop(0)) if isinstance(seq[0], Exception) else seq.pop(0))
    data, remaining, _ = props.api_get("events", {"apiKey": "k"})
    assert data == [{"id": "e1"}] and remaining == "900" and not seq


def test_bad_key_is_not_retried_and_never_printed(monkeypatch, capsys):
    calls = []

    def boom(url, timeout=60):
        calls.append(url)
        raise http_error(401)
    monkeypatch.setattr(props, "RETRY_WAITS", (0, 0))
    monkeypatch.setattr(props.urllib.request, "urlopen", boom)
    with pytest.raises(urllib.error.HTTPError):
        props.api_get("events", {"apiKey": "SECRET-KEY"})
    assert len(calls) == 1
    assert props.why(http_error(401)) == "HTTP 401" and "SECRET-KEY" not in capsys.readouterr().out


def test_one_failed_game_keeps_the_others_and_started_games_are_skipped(monkeypatch):
    now = dt.datetime.now(UTC)
    later, earlier = (now + dt.timedelta(hours=3)).isoformat(), (now - dt.timedelta(hours=1)).isoformat()
    events = [{"id": "ok", "home_team": "Detroit Lions", "away_team": "New York Jets", "commence_time": later},
              {"id": "bad", "home_team": "Buffalo Bills", "away_team": "Los Angeles Chargers", "commence_time": later},
              {"id": "live", "home_team": "Denver Broncos", "away_team": "Los Angeles Rams", "commence_time": earlier}]
    games = [{"home_team": "DET", "away_team": "NYJ"}, {"home_team": "BUF", "away_team": "LAC"}, {"home_team": "DEN", "away_team": "LA"}]
    asked = []

    def fake_get(path, params, as_of=None):
        if path == "events":
            return events, "900", "0"
        asked.append(path)
        if "bad" in path:
            raise urllib.error.URLError("reset")
        return {"bookmakers": [{"key": "dk", "markets": [{"key": "player_rush_yds", "outcomes": [
            {"description": "Breece Hall", "name": "Over", "price": -110, "point": 70.5}]}]}]}, "890", "10"
    monkeypatch.setattr(props, "api_get", fake_get)
    got, _ = props.from_api("k", games)
    assert props.from_api.failed == ["LAC@BUF"]
    assert not any("live" in p for p in asked), "a game in progress must not be pulled live"
    assert any("breece" in n for n in got)


# ------------------------------------------------------------------ the job
def test_after_kickoff_nothing_is_pulled_even_with_force(sunday, monkeypatch):
    monkeypatch.setattr(props, "slate_started", lambda client, slate: True)
    api(sunday, monkeypatch, sunday.full)
    before = len(book_rows(sunday))
    assert run_main("props", RUN + ["--force"], monkeypatch) == 0
    assert run_main("props", RUN + ["--ensure"], monkeypatch) == 0
    assert sunday.calls == [] and len(book_rows(sunday)) == before


def test_ensure_is_free_when_todays_props_are_in(sunday, monkeypatch, capsys):
    stamp(sunday, dt.datetime.now(UTC) - dt.timedelta(minutes=5))
    api(sunday, monkeypatch, sunday.full)
    assert run_main("props", RUN + ["--ensure"], monkeypatch) == 0
    assert sunday.calls == [] and "nothing to pull" in capsys.readouterr().out


def test_ensure_pulls_when_only_last_weeks_rows_exist_and_retries_a_failed_pull(sunday, monkeypatch):
    stamp(sunday, dt.datetime.now(UTC) - dt.timedelta(days=2), keep=40)          # stale and short
    api(sunday, monkeypatch, urllib.error.URLError("reset"), sunday.full)
    assert run_main("props", RUN + ["--ensure"], monkeypatch) == 0
    assert len(sunday.calls) == 2
    assert len(book_rows(sunday)) >= NEED


def test_ensure_reports_failure_and_keeps_stored_books_when_the_key_is_bad(sunday, monkeypatch, capsys):
    stamp(sunday, dt.datetime.now(UTC) - dt.timedelta(days=2), keep=40)
    api(sunday, monkeypatch, http_error(401))
    assert run_main("props", RUN + ["--ensure"], monkeypatch) == 1
    assert len(sunday.calls) == 1, "a bad key is not worth a second try"
    assert len(book_rows(sunday)) == 40
    assert "HTTP 401" in capsys.readouterr().out


def test_ensure_fails_loudly_with_no_key(sunday, monkeypatch):
    sunday.tables["slate_projections"] = [r for r in sunday.rows("slate_projections") if r["method"] != "props"]
    monkeypatch.delenv("ODDS_API_KEY")
    api(sunday, monkeypatch, sunday.full)
    assert run_main("props", RUN + ["--ensure"], monkeypatch) == 1
    assert sunday.calls == []


def test_failed_sportsbook_pull_never_replaces_stored_books_with_kalshi_only(sunday, monkeypatch, capsys):
    stamp(sunday, dt.datetime.now(UTC) - dt.timedelta(hours=7))                   # past the 6 h freshness skip
    kal = dict(list(sunday.full.items())[:60])

    def kalshi(p, games):
        kalshi.last = set(kal)
        return {**kal, **p}
    kalshi.last = set()
    monkeypatch.setattr(props, "merge_kalshi", kalshi)
    api(sunday, monkeypatch, urllib.error.URLError("reset"))
    before = len(book_rows(sunday))
    assert run_main("props", RUN, monkeypatch) == 1
    assert len(book_rows(sunday)) == before and "keeping the stored props" in capsys.readouterr().out


def test_thin_market_is_not_bought_twice_in_a_row_but_is_retried_later(sunday, monkeypatch):
    thin = int(NEED * 0.8)
    stamp(sunday, dt.datetime.now(UTC) - dt.timedelta(minutes=30), keep=thin)
    api(sunday, monkeypatch, sunday.full)
    assert run_main("props", RUN + ["--ensure"], monkeypatch) == 1 and sunday.calls == []
    stamp(sunday, dt.datetime.now(UTC) - dt.timedelta(minutes=props.THIN_WAIT_MIN + 20))
    assert run_main("props", RUN + ["--ensure"], monkeypatch) == 0 and len(sunday.calls) == 1
    assert len(book_rows(sunday)) >= NEED


def test_short_pull_is_written_but_reported(sunday, monkeypatch, capsys):
    sunday.tables["slate_projections"] = [r for r in sunday.rows("slate_projections") if r["method"] != "props"]
    api(sunday, monkeypatch, dict(list(sunday.full.items())[:50]))
    assert run_main("props", RUN + ["--ensure"], monkeypatch) == 1
    assert 0 < len(book_rows(sunday)) <= 50 and "STILL SHORT" in capsys.readouterr().out


def test_forced_pull_that_errors_or_comes_back_thin_keeps_the_morning_props(sunday, monkeypatch, capsys):
    """The 11:35 AM re-pull (--force) before the Sunday rebuild: a failed pull, or one with far fewer sportsbook rows, must
    not delete the 7 AM props; a clean pull that lost a few scratched players is written."""
    stamp(sunday, dt.datetime.now(UTC) - dt.timedelta(hours=4))
    before = len(book_rows(sunday))
    kal = dict(list(sunday.full.items())[:60])

    def kalshi(p, games):
        kalshi.last = set(kal)
        return {**kal, **p}
    kalshi.last = set()
    monkeypatch.setattr(props, "merge_kalshi", kalshi)
    api(sunday, monkeypatch, urllib.error.URLError("reset"))
    assert run_main("props", RUN + ["--force"], monkeypatch) == 1
    assert len(sunday.calls) == 2, "a forced pull that errors is tried once more"
    assert len(book_rows(sunday)) == before and "keeping the stored props" in capsys.readouterr().out
    sunday.calls.clear()
    api(sunday, monkeypatch, dict(list(sunday.full.items())[:before // 2]))          # clean but half the market
    assert run_main("props", RUN + ["--force"], monkeypatch) == 1
    assert len(book_rows(sunday)) == before
    api(sunday, monkeypatch, urllib.error.URLError("reset"), sunday.full)            # first try fails, the retry works
    assert run_main("props", RUN + ["--force"], monkeypatch) == 0
    fewer = dict(list(sunday.full.items())[:before - 5])                             # five scratched players lost their lines
    api(sunday, monkeypatch, fewer)
    assert run_main("props", RUN + ["--force"], monkeypatch) == 0
    assert len(book_rows(sunday)) < before, "a clean forced pull is written even when a few players dropped out"


# ------------------------------------------------------------------ the workflow
def test_workflow_uses_ensure_and_runs_one_refresh_at_a_time():
    import yaml
    wf = yaml.safe_load((ROOT / ".github" / "workflows" / "gameday-refresh.yml").read_text())
    assert wf["concurrency"]["group"] == "gameday-refresh" and wf["concurrency"]["cancel-in-progress"] is False
    step = next(s for s in wf["jobs"]["refresh"]["steps"] if "Sportsbook player props" in s.get("name", ""))
    run = step["run"]
    assert "props.py --source both --ensure" in run
    forced = [ln for ln in run.splitlines() if "--force" in ln and "props.py" in ln]
    assert len(forced) == 1 and 'PROPS_INPUT" = "force"' in run, "--force only on an explicit request"
    assert "hours=3" not in run, "the 3-hour window let the late backup run pay again"


def test_the_9am_retry_is_scheduled_for_both_clocks():
    sql = (ROOT / "supabase" / "pending" / "019_props_retry.sql").read_text()
    assert "'0 13 * * 0'" in sql and "'0 14 * * 0'" in sql and sql.count("'gameday-refresh.yml', 9, 0, '{\"props\":\"true\"}'") == 2


def test_partial_markets_are_kept_as_shadow_rows_only(sunday, monkeypatch):
    """Q486: a player with incomplete core markets (an RB with rush yards + anytime TD, no receiving line) is still
    skipped for the builder, but his lines are kept as method props_partial for a shadow grade."""
    rb = next(r for r in book_rows(sunday) if r["position"] == "RB")
    full = dict(sunday.full)
    lines, td = full[norm_name(rb["player_name"])]
    full[norm_name(rb["player_name"])] = ({k: v for k, v in lines.items() if k == "player_rush_yds"}, td)
    sunday.tables["slate_projections"] = [r for r in sunday.rows("slate_projections") if r["method"] != "props"]
    api(sunday, monkeypatch, full)
    assert run_main("props", RUN + ["--force"], monkeypatch) == 0
    sid = rb["site_player_id"]
    assert not any(r["method"] == "props" and r["site_player_id"] == sid for r in sunday.rows("slate_projections"))
    shadow = [r for r in sunday.rows("slate_projections") if r["method"] == "props_partial"]
    assert [r["site_player_id"] for r in shadow] == [sid]
    assert shadow[0]["components"]["lines"] == {"rush_yds": lines["player_rush_yds"]} and shadow[0]["components"]["partial"]
    assert shadow[0]["mean"] == round(props.calibrated("RB", props.raw_points({"player_rush_yds": lines["player_rush_yds"]}, td)), 2)
