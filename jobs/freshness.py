"""
Freshness watchdog: every input every pipeline reads is checked for age and completeness, refreshed when it is stale,
rechecked, and only escalated to Alex when the refresh did not fix it. It is also the scheduler for the time-critical
workflows, because GitHub's own cron on this repo is unreliable (12/11: nfl-news' every-15-min schedule never fired in
8 hours, nba-daily's 3 PM run fired 14 h late, the nba-news watcher ran twice in two days).

  python jobs/freshness.py tick              # what freshness-watch.yml runs every 5 min (Supabase pg_cron dispatches it):
                                             #   1. dispatch scheduled workflows that are due and haven't run
                                             #   2. check every input; dispatch the refresh for any that is stale
                                             #   3. alert (issue comment) when an input is still bad after 2 refreshes
                                             #   4. write one row per input to table data_freshness (dashboard panel)
  python jobs/freshness.py report            # print the table, change nothing
  python jobs/freshness.py ensure --keys nfl.sim,nfl.props --wait 25
                                             # for a consumer (e.g. the Sunday build): refresh what is stale, wait,
                                             # recheck; exit 1 if still stale after --wait minutes

Rules (the Sunday routine's self-refresh, generalised):
  * each input has a max age that tightens near lock, a completeness floor, and a refresh workflow (+ inputs);
  * a refresh is dispatched at most once per COOLDOWN and HEALS_MAX times until the input is OK again;
  * nothing is refreshed after the slate locks, nor in the 9:15-9:50 ET Sunday build window (a re-sim mid-build would
    change the matrix the build is reading);
  * sportsbook props cost Odds API credits (~84 per NFL main pull): only refreshed when >= CREDIT_FLOOR are left.

Needs SUPABASE_URL + SUPABASE_SERVICE_ROLE_KEY (writes data_freshness / watchdog_log, supabase/pending/021) and a
GitHub token (GITHUB_TOKEN in Actions, needs `actions: write`) to dispatch. ODDS_API_KEY is optional: the credit
count comes from a free endpoint (/v4/sports costs no credits).
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent))
from preflight import Rest, min_book_props, parse_ts  # noqa: E402

ET = ZoneInfo("America/New_York")
UTC = dt.timezone.utc
ROOT = Path(__file__).resolve().parent.parent
REPO = os.environ.get("GITHUB_REPOSITORY") or "alexbfit/gridiron-sim"

COOLDOWN_MIN = 40          # one refresh per input per 40 min (gameday-refresh takes ~10-15 min incl. a 10k re-sim)
HEALS_MAX = 2              # refreshes before escalating to Alex
ALERT_EVERY_H = 6          # repeat an alert for the same input at most this often
CREDIT_FLOOR = 500         # Odds API credits kept back; props refreshes stop below this
CREDIT_WARN = 1500

# ------------------------------------------------------------------ schedule (ET; DST handled by zoneinfo)
# (key, workflow, inputs, days (0=Mon..6=Sun), windows [(start "HH:MM", end "HH:MM", every_min)] or times ["HH:MM"],
#  months, grace_min).  A slot is due when it has passed by <= grace and neither we nor GitHub's own cron started a run
#  of that workflow since the slot.  Workflows already on Supabase pg_cron (nightly-ingest, gameday-refresh) are not
#  re-scheduled here; their outputs are checked below instead.
NFL_MONTHS = (1, 2, 9, 10, 11, 12)
NBA_MONTHS = (1, 2, 3, 4, 5, 6, 10, 11, 12)
ALL = tuple(range(7))


@dataclass
class Sched:
    key: str
    workflow: str
    inputs: dict
    days: tuple
    windows: tuple = ()        # ((start, end, every_min), ...); end may be "24:00"
    times: tuple = ()          # ("HH:MM", ...)
    months: tuple = tuple(range(1, 13))
    grace: int = 20


SCHEDULE = [
    # NFL news archive (PR 53): every 15 min 6 AM-midnight, every 5 min in lock windows, hourly overnight
    Sched("nfl-news", "nfl-news.yml", {}, ALL, windows=(("00:00", "06:00", 60), ("06:00", "24:00", 15)), months=NFL_MONTHS, grace=14),
    Sched("nfl-news-lock-sun", "nfl-news.yml", {}, (6,), windows=(("09:00", "13:00", 5), ("15:00", "16:30", 5), ("19:00", "20:30", 5)),
          months=NFL_MONTHS, grace=4),
    Sched("nfl-news-lock-night", "nfl-news.yml", {}, (0, 3), windows=(("19:00", "20:30", 5),), months=NFL_MONTHS, grace=4),
    # NFL game day
    Sched("inactives-watch", "inactives-watch.yml", {}, (6,), windows=(("11:00", "13:00", 5), ("14:00", "16:30", 5), ("18:30", "20:30", 5)),
          months=NFL_MONTHS, grace=4),
    Sched("inactives-watch-night", "inactives-watch.yml", {}, (0, 3), windows=(("18:30", "20:30", 5),), months=NFL_MONTHS, grace=4),
    Sched("prelock-alerts", "prelock-alerts.yml", {}, (6,), times=("11:45", "15:30", "19:45"), months=NFL_MONTHS),
    Sched("prelock-alerts-night", "prelock-alerts.yml", {}, (0, 3), times=("19:45",), months=NFL_MONTHS),
    Sched("pool-watch", "pool-watch.yml", {}, (6,), times=("09:00", "11:00", "12:30"), months=NFL_MONTHS),
    Sched("live-tracker", "live-tracker.yml", {}, (6,), windows=(("13:00", "24:00", 10),), months=NFL_MONTHS, grace=9),
    Sched("live-tracker-night", "live-tracker.yml", {}, (0, 3), windows=(("20:15", "24:00", 10),), months=NFL_MONTHS, grace=9),
    Sched("live-tracker-late", "live-tracker.yml", {}, (0, 1, 4), windows=(("00:00", "00:45", 10),), months=NFL_MONTHS, grace=9),
    Sched("lobby-scan-weekly", "lobby-scan.yml", {"weekly": "true"}, (5,), times=("18:00",), months=NFL_MONTHS, grace=60),
    Sched("lobby-scan-flags", "lobby-scan.yml", {"weekly": "false"}, (6,), times=("09:00", "11:30"), months=NFL_MONTHS),
    Sched("boom-board", "boom-board.yml", {}, (4, 5, 6), times=("14:00",), months=NFL_MONTHS, grace=90),
    Sched("learn-loop", "learn-loop.yml", {}, (1,), times=("06:30",), months=NFL_MONTHS, grace=120),
    # NBA
    Sched("nba-daily", "nba-daily.yml", {}, ALL, times=("15:00",), months=NBA_MONTHS, grace=90),
    Sched("nba-lobby", "nba-news.yml", {"cmd": "lobby"}, ALL, times=("12:00",), months=NBA_MONTHS, grace=60),
    Sched("nba-news-watch", "nba-news.yml", {"cmd": "watch"}, ALL, windows=(("15:00", "23:30", 10),), months=NBA_MONTHS, grace=9)  # Q645: 3 PM ET so early tips get coverage,
]


def _hm(s: str) -> int:
    h, m = s.split(":")
    return int(h) * 60 + int(m)


def due_slot(s: Sched, now: dt.datetime) -> dt.datetime | None:
    """The most recent slot of s at or before now, if it passed no more than s.grace minutes ago."""
    et = now.astimezone(ET)
    if et.month not in s.months or et.weekday() not in s.days:
        return None
    mins = et.hour * 60 + et.minute
    best = None
    for t in s.times:
        if _hm(t) <= mins:
            best = max(best or -1, _hm(t))
    for a, b, every in s.windows:
        a, b = _hm(a), _hm(b)
        if a <= mins < b:
            best = max(best or -1, a + (mins - a) // every * every)
    if best is None or mins - best > s.grace:
        return None
    return et.replace(hour=best // 60, minute=best % 60, second=0, microsecond=0)


# ------------------------------------------------------------------ GitHub
class GitHub:
    def __init__(self, token=None, dry=False):
        self.token = token or os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
        self.dry = dry

    def _req(self, method, path, body=None):
        req = urllib.request.Request(f"https://api.github.com/repos/{REPO}/{path}", method=method,
                                     data=json.dumps(body).encode() if body is not None else None,
                                     headers={"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28",
                                              "User-Agent": "gridiron-freshness",
                                              **({"Authorization": f"Bearer {self.token}"} if self.token else {})})
        with urllib.request.urlopen(req, timeout=30) as r:
            raw = r.read()
            return json.loads(raw) if raw else None

    def runs_since(self, workflow, since: dt.datetime) -> list[dict]:
        q = urllib.parse.urlencode({"created": f">={since.astimezone(UTC).strftime('%Y-%m-%dT%H:%M:%SZ')}", "per_page": 30})
        try:
            return self._req("GET", f"actions/workflows/{workflow}/runs?{q}").get("workflow_runs", [])
        except Exception as e:
            print(f"  (runs lookup failed for {workflow}: {e})")
            return []

    def dispatch(self, workflow, inputs=None) -> bool:
        if self.dry:
            print(f"  [dry] dispatch {workflow} {inputs or {}}")
            return True
        if not self.token:
            print(f"  no GitHub token - can't dispatch {workflow}")
            return False
        try:
            self._req("POST", f"actions/workflows/{workflow}/dispatches", {"ref": "main", "inputs": inputs or {}})
            print(f"  dispatched {workflow} {inputs or {}}")
            return True
        except urllib.error.HTTPError as e:
            print(f"  dispatch {workflow} failed: {e.code} {e.read()[:200]!r}")
            return False

    def alert(self, body: str):
        title = "Data freshness alerts"
        if self.dry or not self.token:
            print(f"  [alert not posted]\n{body}")
            return
        n = None
        try:
            issues = self._req("GET", "issues?state=open&per_page=100") or []
            n = next((i["number"] for i in issues if i["title"] == title), None)
            if n is None:
                n = self._req("POST", "issues", {"title": title, "body": "Inputs that stayed stale after automatic refreshes (jobs/freshness.py)."})["number"]
            owner = REPO.split("/")[0]
            self._req("POST", f"issues/{n}/comments", {"body": f"@{owner}\n\n{body}"})
        except Exception as e:
            print(f"  alert failed: {e}")
        try:                                           # phone alert too (jobs/notify.py; best-effort)
            from notify import send
            send("Data still stale after auto-refresh", body, 4, tags="hourglass",
                 click=f"https://github.com/{REPO}/issues/{n}" if n else None)
        except Exception as e:
            print(f"  phone alert failed: {e}")


# ------------------------------------------------------------------ state (Supabase)
class Store:
    """data_freshness (one row per input) and watchdog_log (every dispatch / alert). Reads + writes need the service key."""

    def __init__(self, rest: Rest, dry=False):
        self.rest, self.dry = rest, dry

    def load(self) -> dict:
        try:
            return {r["key"]: r for r in self.rest.get("data_freshness", {"select": "*", "limit": "500"})}
        except Exception as e:
            print(f"  (data_freshness unreadable: {e}; run supabase/pending/021_freshness.sql)")
            return {}

    def own_dispatches(self, since: dt.datetime) -> list[dict]:
        try:
            return self.rest.get("watchdog_log", {"select": "key,action,detail,at", "at": f"gte.{since.astimezone(UTC).isoformat()}",
                                                  "action": "eq.dispatch", "limit": "1000"})
        except Exception:
            return []

    def _post(self, table, rows, upsert=False):
        if self.dry or not rows:
            return
        req = urllib.request.Request(f"{self.rest.url}/rest/v1/{table}" + ("?on_conflict=key" if upsert else ""), method="POST",
                                     data=json.dumps(rows, default=str).encode(),
                                     headers={"apikey": self.rest.key, "Authorization": f"Bearer {self.rest.key}", "Content-Type": "application/json",
                                              "Prefer": "resolution=merge-duplicates,return=minimal" if upsert else "return=minimal"})
        try:
            urllib.request.urlopen(req, timeout=30).read()
        except urllib.error.HTTPError as e:
            print(f"  (write {table} failed: {e.code} {e.read()[:300]!r})")
        except Exception as e:
            print(f"  (write {table} failed: {e})")

    COLS = ("key", "area", "consumers", "status", "detail", "updated_at", "age_min", "count", "need", "heal_workflow",
            "heals_since_ok", "last_heal_at", "last_alert_at", "last_action", "checked_at")

    def save(self, rows: list[dict], prev: dict | None = None):
        """PostgREST bulk upserts need every row to carry the same keys: fill each row's gaps from its stored state."""
        prev = prev or {}
        full = []
        for r in rows:
            old = prev.get(r["key"]) or {}
            full.append({c: r[c] if c in r else old.get(c, 0 if c == "heals_since_ok" else None) for c in self.COLS})
        self._post("data_freshness", full, upsert=True)

    def log(self, key, action, detail=""):
        self._post("watchdog_log", [{"key": key, "action": action, "detail": str(detail)[:500]}])


# ------------------------------------------------------------------ input checks
@dataclass
class Check:
    key: str
    area: str
    consumers: str
    status: str = "ok"                  # ok | stale | short | missing | locked | info | warn
    updated_at: dt.datetime | None = None
    detail: str = ""
    heal: tuple | None = None           # (workflow, inputs)
    cost: int = 0                       # Odds API credits a refresh may spend
    count: int | None = None
    need: int | None = None
    alert: bool = True                  # False: refresh it, but never page Alex about it (news collectors)

    @property
    def bad(self):
        return self.status in ("stale", "short", "missing")


def _age_h(t, now):
    return (now - t).total_seconds() / 3600 if t else None


def odds_credits() -> int | None:
    key = os.environ.get("ODDS_API_KEY")
    if not key:
        return None
    try:
        with urllib.request.urlopen(f"https://api.the-odds-api.com/v4/sports?apiKey={key}", timeout=20) as r:   # free endpoint
            v = r.headers.get("x-requests-remaining")
            return int(float(v)) if v is not None else None
    except Exception as e:
        print(f"  (credit check failed: {e})")
        return None


def git_time(path: str) -> dt.datetime | None:
    try:
        out = subprocess.run(["git", "-C", str(ROOT), "log", "-1", "--format=%cI", "--", path], capture_output=True, text=True, timeout=20).stdout.strip()
        return dt.datetime.fromisoformat(out) if out else None
    except Exception:
        return None


INJURY_TASKS = ("gameday-refresh", "nightly-ingest")       # the workflows that run ingest.py + inactives.py


def injuries_checked_at(rest: Rest, now: dt.datetime) -> dt.datetime | None:
    """When the injury steps last RAN cleanly. injury_reports.updated_at only moves when a row changes, so a quiet day
    (Tuesday night, Friday evening before nflverse has the final report) read as stale: two pointless re-sims and an
    alert to Alex, four times in the four days to 12/16. A logged run whose soft-failed list names neither step counts."""
    try:
        runs = rest.get("task_runs", {"select": "task,status,summary,started_at", "task": f"in.({','.join(INJURY_TASKS)})",
                                      "started_at": f"gte.{(now - dt.timedelta(hours=30)).astimezone(UTC).isoformat()}",
                                      "order": "started_at.desc", "limit": "40"})
    except Exception:
        return None
    for r in runs:
        summ = (r.get("summary") or "").lower()
        if r.get("status") in ("ok", "warn", "failed") and summ and "ingest" not in summ and "inactives" not in summ \
                and (r["status"] != "failed" or "soft-failed" in summ):
            return parse_ts(r["started_at"])
    return None


def nfl_checks(rest: Rest, now: dt.datetime, credits: int | None) -> list[Check]:
    REFRESH = ("gameday-refresh.yml", {"props": "false"})
    out = []
    slates = rest.get("slates", {"select": "slate_id,slate_key,week,game_ids,sim_meta,imported_at", "slate_key": "like.DK-*-main",
                                 "order": "imported_at.desc", "limit": "1"})
    if not slates:
        return [Check("nfl.slate", "NFL", "everything", "missing", detail="no main slate", heal=REFRESH)]
    s = slates[0]
    gids = s.get("game_ids") or []
    games = rest.get("games", {"select": "game_id,gameday,gametime,spread_line,total_line,lines_updated_at,roof,forecast_at",
                               "game_id": f"in.({','.join(gids)})"}) if gids else []
    kos = sorted(dt.datetime.fromisoformat(f"{g['gameday']}T{g['gametime']}").replace(tzinfo=ET) for g in games if g.get("gameday") and g.get("gametime"))
    lock = kos[0] if kos else None
    et = now.astimezone(ET)
    hrs = (lock - now).total_seconds() / 3600 if lock else None
    locked = lock is not None and now >= lock
    lock_day = lock is not None and lock.astimezone(ET).date() == et.date()

    # slate: next week's main slate should be in by Wednesday evening once this one is over
    if locked and (et.weekday() in (2, 3, 4, 5) and not (et.weekday() == 2 and et.hour < 18)):
        out.append(Check("nfl.slate", "NFL", "main build, BR board, dashboard", "missing", parse_ts(s["imported_at"]),
                         f"latest main slate {s['slate_key']} already played; next week's DK slate not imported", heal=REFRESH))
        return out
    out.append(Check("nfl.slate", "NFL", "main build, BR board, dashboard", "locked" if locked else "ok", parse_ts(s["imported_at"]),
                     f"{s['slate_key']}, {len(games)} games, lock {lock.strftime('%a %-I:%M %p') if lock else '?'}"))
    if locked:
        return out

    # sim: <= 30 h old; <= 14 h within 2 days of lock; on lock day from 6:30 AM
    sm = s.get("sim_meta") or {}
    run_at = parse_ts(sm.get("run_at"))
    limit_h = 30 if hrs is None or hrs > 48 else 14
    floor = dt.datetime.combine(et.date(), dt.time(6, 30), ET) if lock_day and et.hour * 60 + et.minute >= 7 * 60 + 40 else None
    stale = run_at is None or _age_h(run_at, now) > limit_h or (floor and run_at < floor)
    out.append(Check("nfl.sim", "NFL", "main build, Sun-Mon, late swap, BR board, edges", "stale" if stale else "ok", run_at,
                     f"{sm.get('n_sims', '?')} draws" + (f"; must be after {floor:%-I:%M %p}" if floor else f"; max age {limit_h} h"), heal=REFRESH))

    # game lines
    no_line = [g["game_id"] for g in games if g.get("spread_line") is None or g.get("total_line") is None]
    lu = [parse_ts(g.get("lines_updated_at")) for g in games]
    oldest = min((t for t in lu if t), default=None)
    limit_h = 6 if lock_day else 26
    st = "missing" if no_line else "stale" if oldest is None or _age_h(oldest, now) > limit_h else "ok"
    out.append(Check("nfl.lines", "NFL", "sim, RB rule, QB gap", st, oldest,
                     (f"{len(no_line)} games without lines; " if no_line else "") + f"max age {limit_h} h", heal=REFRESH, count=len(games) - len(no_line), need=len(games)))

    # weather (outdoor)
    outdoor = [g for g in games if (g.get("roof") or "outdoors") in ("outdoors", "open")]
    fts = [parse_ts(g.get("forecast_at")) for g in outdoor]
    oldest = min((t for t in fts if t), default=None) if all(fts) else None
    limit_h = 8 if lock_day else 26
    st = "ok" if not outdoor else "stale" if oldest is None or _age_h(oldest, now) > limit_h else "ok"
    out.append(Check("nfl.weather", "NFL", "sim (wind)", st, oldest, f"{len(outdoor)} outdoor games, max age {limit_h} h", heal=REFRESH))

    # injury reports (Wed-Sun)
    inj = rest.get("injury_reports", {"select": "updated_at", "order": "updated_at.desc", "limit": "1"})
    inj_at = max(filter(None, [parse_ts(inj[0]["updated_at"]) if inj else None, injuries_checked_at(rest, now)]), default=None)
    in_week = et.weekday() in (2, 3, 4, 5, 6)
    st = "stale" if in_week and (inj_at is None or _age_h(inj_at, now) > (8 if lock_day else 14)) else "ok"
    out.append(Check("nfl.injuries", "NFL", "sim play chances, BR board", st, inj_at, "Wed-Sun max age 14 h (8 h on lock day)", heal=REFRESH))

    # sportsbook props: on lock day from 7:40 AM they must be today's and complete
    props = rest.get("slate_projections", {"select": "updated_at,components", "slate_id": f"eq.{s['slate_id']}", "method": "eq.props", "limit": "3000"})
    newest = max((parse_ts(r["updated_at"]) for r in props), default=None)
    need = min_book_props(len(gids), s.get("week"))
    if lock_day and et.hour * 60 + et.minute >= 7 * 60 + 40:      # the 7 AM pg_cron refresh gets the first go
        since = dt.datetime.combine(et.date(), dt.time(6, 0), ET)
        books = sum(1 for r in props if "odds" in ((r.get("components") or {}).get("src") or []) and parse_ts(r["updated_at"]) >= since)
        st = "short" if books < need else "ok"
        detail = f"{books} sportsbook rows since 6 AM (need {need})"
    else:
        books = sum(1 for r in props if "odds" in ((r.get("components") or {}).get("src") or []))
        st, detail = "info", f"{books} sportsbook + {len(props) - books} Kalshi-only rows; Sunday pull at 7 AM"
    out.append(Check("nfl.props", "NFL", "main build (props 1.0), BR board, Sun-Mon", st, newest, detail,
                     heal=("gameday-refresh.yml", {"props": "true"}), cost=90, count=books, need=need))

    # Battle Royale board: must be built on the current sim and use props when they're complete
    try:
        meta = json.loads((ROOT / "web/data/draft_board.json").read_text())[0]
        made = dt.datetime.strptime(meta["made"], "%Y-%m-%d %H:%M UTC").replace(tzinfo=UTC)
        behind = run_at and made < run_at - dt.timedelta(minutes=90)
        no_props = meta.get("setup") == "none" and books >= need
        st = "stale" if behind or no_props else "ok"
        out.append(Check("nfl.br_board", "NFL", "Battle Royale draft board", st, made,
                         f"{meta.get('slate')} setup {meta.get('setup')}" + ("; older than the sim" if behind else "") + ("; props are in but board ran without them" if no_props else ""),
                         heal=REFRESH))
    except Exception as e:
        out.append(Check("nfl.br_board", "NFL", "Battle Royale draft board", "warn", detail=f"board unreadable: {e}"))
    return out


def news_checks(now: dt.datetime) -> list[Check]:
    et = now.astimezone(ET)
    out = []
    if et.month in NFL_MONTHS:
        t = git_time("data/news/nfl")
        limit = 90 if 6 <= et.hour else 150
        st = "stale" if t is None or (now - t).total_seconds() / 60 > limit else "ok"
        out.append(Check("nfl.news", "NFL", "news archive (boom tests)", st, t, f"max age {limit} min", heal=("nfl-news.yml", {}), alert=False))
    if et.month in NBA_MONTHS and 17 <= et.hour < 24:
        day = et.date().isoformat()
        t = git_time(f"data/sports/nba/{day}")
        has_slate = (ROOT / f"data/sports/nba/{day}/projections.csv").exists() or (ROOT / f"data/sports/nba/{day}/showdown").exists()
        if has_slate:
            st = "stale" if t is None or (now - t).total_seconds() / 60 > 40 else "ok"
            out.append(Check("nba.news", "NBA", "late swaps, Showdown auto-rebuild", st, t, "watcher every 10 min 5-11:30 PM",
                             heal=("nba-news.yml", {"cmd": "watch"}), alert=False))
    return out


def nba_checks(rest: Rest, now: dt.datetime) -> list[Check]:
    et = now.astimezone(ET)
    if et.month not in NBA_MONTHS:
        return []
    day = et.date().isoformat()
    out = []
    info = ROOT / f"data/sports/nba/{day}/projections_info.json"
    if info.exists():
        d = json.loads(info.read_text())
        n, fb = d.get("players") or 0, d.get("fallback") or 0
        share = fb / n if n else 0
        st = "warn" if share > 0.25 else "ok"
        out.append(Check("nba.props", "NBA", "classic build", st, git_time(str(info.relative_to(ROOT))),
                         f"{n} players, {d.get('full', 0)} full props, {fb} no-props fallback ({share:.0%})", count=n - fb, need=n))
    elif et.hour * 60 + et.minute >= 15 * 60 + 45:
        try:
            runs = rest.get("task_runs", {"select": "status,summary,started_at", "task": "eq.nba-daily",
                                          "started_at": f"gte.{dt.datetime.combine(et.date(), dt.time(14, 30), ET).astimezone(UTC).isoformat()}",
                                          "order": "started_at.desc", "limit": "1"})
        except Exception:
            runs = []
        r = runs[0] if runs else None
        if r and r["status"] in ("ok", "skipped", "warn"):
            out.append(Check("nba.daily", "NBA", "classic build", "info", parse_ts(r["started_at"]), (r.get("summary") or "ran, no files")[:120]))
        elif et.hour < 19:                          # after first tip a rebuild is pointless
            out.append(Check("nba.daily", "NBA", "classic build", "missing", parse_ts(r["started_at"]) if r else None,
                             f"no 3 PM build today ({r['status'] if r else 'never started'})", heal=("nba-daily.yml", {})))
    return out


def credit_check(credits: int | None, now) -> Check:
    if credits is None:
        return Check("odds_api.credits", "Ops", "props, odds, NBA props", "info", detail="no ODDS_API_KEY here / lookup failed")
    st = "warn" if credits < CREDIT_WARN else "ok"
    return Check("odds_api.credits", "Ops", "props, odds, NBA props", st, now, f"{credits} credits left (props refresh stops under {CREDIT_FLOOR})", count=credits)


def collect(rest: Rest, now: dt.datetime, credits=None) -> list[Check]:
    checks = [credit_check(credits, now)]
    for fn, args in ((nfl_checks, (rest, now, credits)), (news_checks, (now,)), (nba_checks, (rest, now))):
        try:
            checks += fn(*args)
        except Exception as e:
            checks.append(Check(f"{fn.__name__}.error", "Ops", "watchdog", "warn", detail=f"check failed: {e}"))
    return checks


# ------------------------------------------------------------------ policy
QUIET_SUNDAY = (("09:15", "09:50"),      # the 9:30 main build is reading the sim file
                ("11:30", "12:15"))      # the 11:40 rebuild (it dispatches its own refresh with fresh props at 11:35)


def quiet(now: dt.datetime) -> bool:
    """Sunday build windows: a build is reading the sim file; don't start a re-sim under it."""
    et = now.astimezone(ET)
    mins = et.hour * 60 + et.minute
    return et.weekday() == 6 and any(_hm(a) <= mins < _hm(b) for a, b in QUIET_SUNDAY)


def decide(c: Check, prev: dict | None, now: dt.datetime, credits: int | None) -> tuple[str, dict]:
    """-> (action, new state fields). action: none | heal | alert | blocked."""
    prev = prev or {}
    heals = int(prev.get("heals_since_ok") or 0)
    last_heal = parse_ts(prev.get("last_heal_at"))
    last_alert = parse_ts(prev.get("last_alert_at"))
    if not c.bad:
        return "none", {"heals_since_ok": 0}
    cooled = last_heal is None or now - last_heal >= dt.timedelta(minutes=COOLDOWN_MIN)
    if c.heal and heals < HEALS_MAX and cooled:
        if quiet(now):
            return "blocked", {}
        if c.cost and (credits is None or credits - c.cost < CREDIT_FLOOR):
            pass                                       # can't afford it: escalate instead
        else:
            return "heal", {"heals_since_ok": heals + 1, "last_heal_at": now.isoformat()}
    if not cooled:
        return "none", {}                              # a refresh is still running / just ran: recheck next tick
    if not c.alert:
        return "none", {"heals_since_ok": 0}           # start another round of refreshes, no page
    if last_alert is None or now - last_alert >= dt.timedelta(hours=ALERT_EVERY_H):
        return "alert", {"last_alert_at": now.isoformat()}
    return "none", {}


def row(c: Check, now, extra) -> dict:
    return {"key": c.key, "area": c.area, "consumers": c.consumers, "status": c.status, "detail": c.detail[:300],
            "updated_at": c.updated_at.isoformat() if c.updated_at else None,
            "age_min": round((now - c.updated_at).total_seconds() / 60) if c.updated_at else None,
            "count": c.count, "need": c.need, "heal_workflow": c.heal[0] if c.heal else None,
            "checked_at": now.isoformat(), **extra}


def run_schedule(gh: GitHub, store: Store, now: dt.datetime) -> list[dict]:
    run_schedule.sent = set()
    rows = []
    mine = store.own_dispatches(now - dt.timedelta(hours=3))
    for s in SCHEDULE:
        slot = due_slot(s, now)
        if slot is None:
            continue
        tag = f"{s.key}@{slot.isoformat()}"
        if any(m["key"] == f"sched.{s.key}" and m.get("detail") == tag for m in mine):
            continue
        runs = gh.runs_since(s.workflow, slot - dt.timedelta(minutes=2))
        if runs:
            continue
        if gh.dispatch(s.workflow, s.inputs):
            store.log(f"sched.{s.key}", "dispatch", tag)
            mine.append({"key": f"sched.{s.key}", "detail": tag})
            run_schedule.sent.add((s.workflow, json.dumps(s.inputs, sort_keys=True)))
            rows.append({"key": f"sched.{s.key}", "area": "Schedule", "consumers": s.workflow, "status": "ok",
                         "detail": f"dispatched slot {slot:%a %-I:%M %p ET}", "updated_at": now.isoformat(), "age_min": 0,
                         "checked_at": now.isoformat(), "heal_workflow": s.workflow})
    return rows


def tick(dry=False, now=None):
    now = now or dt.datetime.now(UTC)
    rest, gh = Rest(), GitHub(dry=dry)
    store = Store(rest, dry=dry)
    print(f"freshness tick {now.astimezone(ET):%a %Y-%m-%d %-I:%M %p ET}")
    sched_rows = run_schedule(gh, store, now)
    credits = odds_credits()
    checks = collect(rest, now, credits)
    state = store.load()
    rows, alerts, healed = [], [], set(run_schedule.sent)
    for c in checks:
        action, extra = decide(c, state.get(c.key), now, credits)
        if action == "heal":
            wf = (c.heal[0], json.dumps(c.heal[1], sort_keys=True))
            if wf in healed or (wf[0] in {w for w, _ in healed} and not c.heal[1]) or gh.dispatch(*c.heal):          # one dispatch per workflow+inputs per tick
                healed.add(wf)
                store.log(c.key, "dispatch", f"{c.heal[0]} {c.heal[1]} - {c.status}: {c.detail}")
                extra["last_action"] = f"refresh {c.heal[0]} {now.astimezone(ET):%-I:%M %p}"
            else:
                # the dispatch itself failed (GitHub API error): it used to count as one of the two refreshes and start
                # the 40-minute cooldown, so two API blips escalated to Alex with nothing refreshed. Try again next tick.
                extra = {"last_action": f"refresh dispatch FAILED {now.astimezone(ET):%-I:%M %p}"}
        elif action == "alert":
            alerts.append(f"- **{c.key}** ({c.consumers}): {c.status} — {c.detail}; last updated "
                          f"{c.updated_at.astimezone(ET):%a %-I:%M %p ET}" if c.updated_at else f"- **{c.key}** ({c.consumers}): {c.status} — {c.detail}; never updated")
            store.log(c.key, "alert", c.detail)
            extra["last_action"] = f"alerted {now.astimezone(ET):%-I:%M %p}"
        elif action == "blocked":
            extra["last_action"] = "refresh held (Sunday build window)"
        print(f"  {c.status:<7} {c.key:<18} {c.detail}" + (f"  -> {action}" if action != "none" else ""))
        rows.append(row(c, now, extra))
    rows.append({"key": "watchdog", "area": "Ops", "consumers": "everything", "status": "ok", "detail": f"{len(checks)} inputs checked",
                 "updated_at": now.isoformat(), "age_min": 0, "checked_at": now.isoformat()})
    store.save(rows + sched_rows, state)
    if alerts:
        gh.alert("Still stale after automatic refreshes:\n\n" + "\n".join(alerts) +
                 "\n\nThe watchdog refreshed each of these up to twice. Check the linked workflow's last run.")
    return rows


def ensure(keys: list[str], wait_min: int, dry=False) -> int:
    rest, gh = Rest(), GitHub(dry=dry)
    deadline = time.time() + wait_min * 60
    dispatched = set()
    while True:
        now = dt.datetime.now(UTC)
        credits = odds_credits()
        bad = [c for c in collect(rest, now, credits) if c.key in keys and c.bad]
        if not bad:
            print(f"fresh: {', '.join(keys)}")
            return 0
        for c in bad:
            print(f"  {c.status} {c.key}: {c.detail}")
            if c.heal and c.heal[0] + json.dumps(c.heal[1]) not in dispatched and not (c.cost and (credits or 0) - c.cost < CREDIT_FLOOR):
                gh.dispatch(*c.heal)
                dispatched.add(c.heal[0] + json.dumps(c.heal[1]))
        if time.time() > deadline:
            print(f"STILL STALE after {wait_min} min: {', '.join(c.key for c in bad)}")
            return 1
        time.sleep(60)


def report():
    now = dt.datetime.now(UTC)
    for c in collect(Rest(), now, odds_credits()):
        age = f"{(now - c.updated_at).total_seconds() / 3600:5.1f} h" if c.updated_at else "   — "
        print(f"{c.status:<7} {c.key:<18} {age}  {c.detail}")


def main(argv=None):
    ap = argparse.ArgumentParser(description="Freshness watchdog")
    ap.add_argument("cmd", choices=["tick", "report", "ensure"])
    ap.add_argument("--keys", default="nfl.sim,nfl.props,nfl.lines,nfl.injuries")
    ap.add_argument("--wait", type=int, default=25, help="ensure: minutes to wait for refreshes")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    if a.cmd == "tick":
        tick(a.dry_run)
        return 0
    if a.cmd == "report":
        report()
        return 0
    return ensure([k.strip() for k in a.keys.split(",")], a.wait, a.dry_run)


if __name__ == "__main__":
    sys.exit(main())
