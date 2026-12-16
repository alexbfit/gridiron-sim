import datetime as dt

import freshness as fr
from preflight import min_book_props

ET = fr.ET
UTC = dt.timezone.utc


def at(s):
    return dt.datetime.fromisoformat(s).replace(tzinfo=ET).astimezone(UTC)


def S(key):
    return next(s for s in fr.SCHEDULE if s.key == key)


def test_due_slot_fixed_time_and_grace():
    s = S("nba-daily")                                   # 3:00 PM ET daily, grace 90
    assert fr.due_slot(s, at("2026-12-12T14:59")) is None
    assert fr.due_slot(s, at("2026-12-12T15:03")).strftime("%H:%M") == "15:00"
    assert fr.due_slot(s, at("2026-12-12T16:29")) is not None
    assert fr.due_slot(s, at("2026-12-12T16:31")) is None  # past grace: the data check takes over
    assert fr.due_slot(s, at("2026-08-12T15:03")) is None  # off-season month


def test_due_slot_window_and_dst():
    s = S("nfl-news")
    assert fr.due_slot(s, at("2026-12-12T10:22")).strftime("%H:%M") == "10:15"
    assert fr.due_slot(s, at("2026-12-12T03:10")).strftime("%H:%M") == "03:00"
    # same ET wall clock in EDT and EST
    assert fr.due_slot(s, at("2026-10-04T10:16")).strftime("%H:%M") == "10:15"
    w = S("nba-news-watch")
    assert fr.due_slot(w, at("2026-12-12T14:59")) is None
    assert fr.due_slot(w, at("2026-12-12T15:05")).strftime("%H:%M") == "15:00"
    assert fr.due_slot(w, at("2026-12-12T23:25")).strftime("%H:%M") == "23:20"


def test_sunday_only_entries():
    assert fr.due_slot(S("inactives-watch"), at("2026-12-13T11:41")).strftime("%H:%M") == "11:40"   # Sunday
    assert fr.due_slot(S("inactives-watch"), at("2026-12-12T11:41")) is None                        # Saturday


def chk(status="stale", heal=("gameday-refresh.yml", {}), cost=0, alert=True):
    return fr.Check("nfl.sim", "NFL", "x", status, heal=heal, cost=cost, alert=alert)


def test_decide_heals_then_alerts():
    now = at("2026-12-12T12:00")
    a, st = fr.decide(chk(), None, now, 5000)
    assert a == "heal" and st["heals_since_ok"] == 1
    prev = {"heals_since_ok": 1, "last_heal_at": (now - dt.timedelta(minutes=10)).isoformat()}
    assert fr.decide(chk(), prev, now, 5000)[0] == "none"            # cooling down: the refresh is running
    prev["last_heal_at"] = (now - dt.timedelta(minutes=45)).isoformat()
    assert fr.decide(chk(), prev, now, 5000)[0] == "heal"
    prev["heals_since_ok"] = 2
    a, st = fr.decide(chk(), prev, now, 5000)
    assert a == "alert"
    prev["last_alert_at"] = st["last_alert_at"]
    assert fr.decide(chk(), prev, now, 5000)[0] == "none"             # no repeat inside 6 h
    assert fr.decide(chk("ok"), prev, now, 5000) == ("none", {"heals_since_ok": 0})


def test_decide_credit_floor_and_quiet_window():
    now = at("2026-12-13T08:00")
    assert fr.decide(chk("short", cost=90), None, now, 550)[0] == "alert"   # can't afford a props pull
    assert fr.decide(chk("short", cost=90), None, now, 5000)[0] == "heal"
    assert fr.decide(chk(), None, at("2026-12-13T09:30"), 5000)[0] == "blocked"


def test_news_never_pages():
    now = at("2026-12-12T12:00")
    prev = {"heals_since_ok": 2, "last_heal_at": (now - dt.timedelta(hours=1)).isoformat()}
    assert fr.decide(chk(alert=False), prev, now, 5000) == ("none", {"heals_since_ok": 0})


def test_props_threshold_tolerates_a_short_pull():
    assert min_book_props(12) == 138            # wk14 pulled 149: complete
    assert min_book_props(11) == 127
    assert min_book_props(0) == 150


class StubRest:
    def __init__(self, tables):
        self.t = tables

    def get(self, path, params=None, count=False):
        return list(self.t.get(path, []))


def nfl_rest(sim_at, books, book_at):
    games = [{"game_id": f"g{i}", "gameday": "2026-12-13", "gametime": "13:00", "spread_line": -3, "total_line": 44,
              "lines_updated_at": book_at, "roof": "dome", "forecast_at": None} for i in range(12)]
    return StubRest({
        "slates": [{"slate_id": 1, "slate_key": "DK-2026-14-main", "game_ids": [g["game_id"] for g in games],
                    "sim_meta": {"run_at": sim_at, "n_sims": 10000}, "imported_at": "2026-12-10T23:30:00+00:00"}],
        "games": games,
        "injury_reports": [{"updated_at": book_at}],
        "slate_projections": [{"updated_at": book_at, "components": {"src": ["odds"]}}] * books,
    })


def test_nfl_lock_day_sim_and_props():
    now = at("2026-12-13T08:00")
    fresh = "2026-12-13T12:10:00+00:00"           # 7:10 AM ET
    cs = {c.key: c for c in fr.nfl_checks(nfl_rest(fresh, 149, fresh), now, 5000)}
    assert cs["nfl.sim"].status == "ok" and cs["nfl.props"].status == "ok"
    old = "2026-12-12T23:40:00+00:00"             # Sat 6:40 PM ET sim, props never pulled today
    cs = {c.key: c for c in fr.nfl_checks(nfl_rest(old, 149, old), now, 5000)}
    assert cs["nfl.sim"].status == "stale" and cs["nfl.props"].status == "short"
    assert cs["nfl.props"].heal == ("gameday-refresh.yml", {"props": "true"})


def test_nfl_after_lock_is_frozen():
    cs = fr.nfl_checks(nfl_rest("2026-12-12T23:40:00+00:00", 0, "2026-12-12T23:40:00+00:00"), at("2026-12-13T14:00"), 5000)
    assert [c.status for c in cs] == ["locked"]


def test_save_sends_uniform_rows_and_keeps_state():
    sent = []
    st = fr.Store(None)
    st._post = lambda table, rows, upsert=False: sent.extend(rows)
    prev = {"nfl.sim": {"key": "nfl.sim", "heals_since_ok": 1, "last_heal_at": "2026-12-12T05:00:00+00:00"}}
    st.save([{"key": "nfl.sim", "status": "stale"}, {"key": "watchdog", "status": "ok", "checked_at": "x"}], prev)
    assert len({tuple(sorted(r)) for r in sent}) == 1
    assert sent[0]["heals_since_ok"] == 1 and sent[0]["last_heal_at"].startswith("2026-12-12T05:00")
    assert sent[1]["heals_since_ok"] == 0
