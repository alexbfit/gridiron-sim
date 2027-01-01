"""
Sportsbook player props -> projections (slate_projections, method = 'props').

Why: on 2024 weeks 1-15 a projection implied by the books' player props (yards / receptions / TD lines)
predicted actual DK points far better than our sim (r .48 vs .35; MAE 5.9 vs 6.5) and better than a
FantasyPros-style consensus (.42). The builder therefore pulls each player's sim mean toward the props
mean (build_lineups --props, default 0.85) and rescales his sim draws to match, keeping the sim's
variance and correlation structure.

Source: The Odds API (same ODDS_API_KEY as jobs/odds.py). Player props are per-event requests and
cost (markets x regions) credits each: 6 markets x 1 region x ~14 games = ~84 credits per pull on the
500/month free tier, so it is PAID FOR once per week: the Sunday 7 AM ET gameday-refresh. Every later Sunday-morning
refresh runs `--ensure`, which pulls again only when today's sportsbook rows are missing or short.

  python jobs/props.py                 # latest slate, live API
  python jobs/props.py --dry-run       # fetch + match, no writes
  python jobs/props.py --source both --ensure   # Sunday: pull only if today's sportsbook rows are missing; exit 1 if still short
  python jobs/props.py --file props.csv --week 5 --slate-key DK-2024-05-main   # archive CSV (backtests)

Projection = calibrated( pass_yds*0.04 + pass_tds*4 - ints + rush_yds*0.1 + receptions + rec_yds*0.1 + P(anytime TD)*6 )
using the median line across books and a de-vigged anytime-TD probability. Lines are medians, which
understate means (skew), so a per-position linear calibration fitted on 2024 is applied (slope ~1.3).
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import gzip
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

from common import slate_started, chunked, fetch_all, get_client, norm_name
from sharp_books import PROPS_BOOKS, shadow_out

try:
    import odds_credits   # Q674 credit ledger (info only)
except ImportError:
    odds_credits = None

API = "https://api.the-odds-api.com/v4/sports/americanfootball_nfl"
# Historical snapshots (paid plans): same paths under /historical, plus date=<ISO>; the payload is wrapped in
# {"timestamp", "previous_timestamp", "next_timestamp", "data": ...}. Costs ~10x the live call per market.
API_HIST = "https://api.the-odds-api.com/v4/historical/sports/americanfootball_nfl"
MARKETS = ["player_pass_yds", "player_pass_tds", "player_rush_yds", "player_reception_yds", "player_receptions", "player_anytime_td"]
TD_DEVIG = 0.88                       # anytime-TD "Yes" prices carry ~12% vig one-sided
# actual ~= a + b * raw_props, fitted per position on real Sunday 7 AM lines, 2025 wk1-18 (2,656 players who played;
# raw uses the price-based pass TDs / receptions). The first fit (2024 file, slopes 1.26-1.35) came from a props dump with
# post-kickoff lines and is void.
CALIB = {"QB": (-2.24, 1.127), "RB": (1.41, 1.039), "WR": (0.30, 1.064), "TE": (0.24, 1.067)}
NAME_TO_ABBR = {
    "Arizona Cardinals": "ARI", "Atlanta Falcons": "ATL", "Baltimore Ravens": "BAL", "Buffalo Bills": "BUF",
    "Carolina Panthers": "CAR", "Chicago Bears": "CHI", "Cincinnati Bengals": "CIN", "Cleveland Browns": "CLE",
    "Dallas Cowboys": "DAL", "Denver Broncos": "DEN", "Detroit Lions": "DET", "Green Bay Packers": "GB",
    "Houston Texans": "HOU", "Indianapolis Colts": "IND", "Jacksonville Jaguars": "JAX", "Kansas City Chiefs": "KC",
    "Las Vegas Raiders": "LV", "Los Angeles Chargers": "LAC", "Los Angeles Rams": "LA", "Miami Dolphins": "MIA",
    "Minnesota Vikings": "MIN", "New England Patriots": "NE", "New Orleans Saints": "NO", "New York Giants": "NYG",
    "New York Jets": "NYJ", "Philadelphia Eagles": "PHI", "Pittsburgh Steelers": "PIT", "San Francisco 49ers": "SF",
    "Seattle Seahawks": "SEA", "Tampa Bay Buccaneers": "TB", "Tennessee Titans": "TEN", "Washington Commanders": "WAS",
}


def implied(price) -> float:
    p = float(price)
    return 100 / (p + 100) if p > 0 else -p / (-p + 100)


YPR = {"RB": 8.0, "WR": 11.5, "TE": 10.5}       # yards per reception used to fill one missing receiving market from the other


def complete(pos: str, lines: dict) -> bool:
    """Books post markets in stages (anytime TD first, receiving lines last). A projection built from a
    partial set would be badly low, so a player only gets a props projection when his core markets exist:
    QB pass yds + pass TDs; RB rush yds + one receiving market; WR/TE one receiving market."""
    has = lambda m: m in lines
    if pos == "QB":
        return has("player_pass_yds") and has("player_pass_tds")
    if pos == "RB":
        return has("player_rush_yds") and (has("player_reception_yds") or has("player_receptions"))
    if pos in ("WR", "TE"):
        return has("player_reception_yds") or has("player_receptions")
    return False


def fill_receiving(pos: str, lines: dict) -> dict:
    """If only one of receptions / receiving yards is posted, derive the other from position yards-per-catch."""
    lines = dict(lines)
    y = YPR.get(pos)
    if y:
        if "player_reception_yds" in lines and "player_receptions" not in lines:
            lines["player_receptions"] = lines["player_reception_yds"] / y
        elif "player_receptions" in lines and "player_reception_yds" not in lines:
            lines["player_reception_yds"] = lines["player_receptions"] * y
    return lines


def partial_row(slate: dict, c: dict, lines: dict, td: float, src: list, stamp: str) -> dict:
    """A player whose core markets are incomplete (e.g. an RB with a rush line and anytime TD but no receiving line).
    The builder never reads these: they are kept (method "props_partial", every posted market) so that a
    calibrated rush + TD projection can be shadow-graded against the live sim x --ext-missing discount (Q486, 12/9).
    2024-25 hold-out: for partial RBs, rush + TD alone ties SaberSim (2025 r .305 vs .311)."""
    raw = raw_points(lines, td)
    return {"slate_id": slate["slate_id"], "site_player_id": c["site_player_id"], "player_id": c["player_id"],
            "player_name": c["player_name"], "position": c["position"], "team": c["team"], "salary": c["salary"],
            "method": "props_partial", "mean": round(calibrated(c["position"], raw), 2), "median": round(raw, 2),
            "components": {"lines": {k.replace("player_", ""): v for k, v in lines.items()}, "td_prob": round(td, 3),
                           "raw": round(raw, 2), "src": src, "partial": True},
            "updated_at": stamp}


def raw_points(lines: dict, td_prob: float) -> float:
    L = lambda m: lines.get(m, 0.0)
    pts = (L("player_pass_yds") * 0.04 + L("player_pass_tds") * 4 - L("player_pass_interceptions")
           + L("player_rush_yds") * 0.1 + L("player_receptions") + L("player_reception_yds") * 0.1 + td_prob * 6)
    if L("player_pass_yds") >= 300:
        pts += 3
    return pts


def calibrated(pos: str, raw: float) -> float:
    a, b = CALIB.get(pos, (0.0, 1.0))
    return max(0.0, a + b * raw)


# ------------------------------------------------------------------ sources
# One Odds API request is retried on a timeout, a dropped connection, 429 or 5xx. A bad key (401) or a bad request
# is not: asking again cannot fix it. Waits are module-level so the tests can zero them.
RETRY_WAITS = (4, 12)
RETRY_HTTP = (429, 500, 502, 503, 504)


def why(e) -> str:
    """Short reason for a failed request. Never the URL: it carries the API key and Actions logs are public."""
    if isinstance(e, urllib.error.HTTPError):
        return f"HTTP {e.code}"
    return type(e).__name__ + (f": {e.reason}" if getattr(e, "reason", None) else "")


def api_get(path, params, as_of: str | None = None):
    """Live call, or the historical snapshot nearest BEFORE `as_of` (ISO 8601 UTC, e.g. 2026-09-27T11:00:00Z)."""
    if as_of:
        params = {**params, "date": as_of}
    q = urllib.parse.urlencode(params)
    url = f"{API_HIST if as_of else API}/{path}?{q}"
    last = None
    for attempt in range(len(RETRY_WAITS) + 1):
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                data = json.load(r)
                if as_of and isinstance(data, dict) and "data" in data:
                    snap = data.get("timestamp")
                    if snap and api_get.snap != snap:
                        print(f"  historical snapshot {snap} (asked {as_of})")
                        api_get.snap = snap
                    data = data["data"]
                if odds_credits and not as_of:
                    odds_credits.note(r.headers, "props", path)
                elif odds_credits:
                    odds_credits.note(r.headers, "props-hist", path)
                return data, r.headers.get("x-requests-remaining"), r.headers.get("x-requests-used")
        except urllib.error.HTTPError as e:
            if e.code not in RETRY_HTTP:
                raise
            last = e
        except (urllib.error.URLError, TimeoutError, ConnectionError, json.JSONDecodeError) as e:
            last = e
        if attempt < len(RETRY_WAITS):
            print(f"  Odds API request failed ({why(last)}) - try {attempt + 2} of {len(RETRY_WAITS) + 1} in {RETRY_WAITS[attempt]}s")
            time.sleep(RETRY_WAITS[attempt])
    raise last
api_get.snap = None


# Count stats (pass TDs, receptions) are quoted at coarse half-points (almost every QB is "1.5 TDs"), so the point alone
# carries little information — the Over/Under PRICES do. For these markets the projection uses the Poisson mean implied
# by each book's de-vigged over price (averaged over books) instead of the median point. 2025 Sunday 7 AM lines:
# pass TDs r .17 -> .28 vs actual (SaberSim .32); QB DK value-over-salary r .18 -> .25; all positions .329 -> .344
# (SaberSim .346).
PRICED_COUNTS = ("player_pass_tds", "player_receptions")


def _pois_sf(lam: float, k: float) -> float:
    """P(X > k) for X ~ Poisson(lam) and a half-point line k."""
    n = int(np.floor(k))
    term, cdf = np.exp(-lam), 0.0
    for i in range(n + 1):
        if i:
            term *= lam / i
        cdf += term
    return 1.0 - cdf


def poisson_mean(p_over: float, point: float) -> float:
    lo, hi = 0.01, 15.0
    for _ in range(50):
        mid = (lo + hi) / 2
        if _pois_sf(mid, point) < p_over:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def collect(outcomes_iter):
    """outcomes_iter yields (player, market, label, price, point[, bookmaker]). Returns {player: (lines, td_prob)}.
    Yardage markets: median point across books. Pass TDs / receptions: Poisson mean from the de-vigged over price
    (needs the bookmaker to pair each book's Over with its Under; falls back to the median point)."""
    lines, tds = defaultdict(lambda: defaultdict(list)), defaultdict(list)
    ou = defaultdict(dict)
    for item in outcomes_iter:
        player, market, label, price, point = item[:5]
        book = item[5] if len(item) > 5 else None
        if shadow_out(book):
            continue
        n = norm_name(player)
        if market == "player_anytime_td" and label == "Yes":
            tds[n].append(implied(price))
        elif label == "Over" and point not in (None, ""):
            lines[n][market].append(float(point))
        if market in PRICED_COUNTS and book and label in ("Over", "Under") and point not in (None, "") and price not in (None, ""):
            ou[(n, market, book)][label] = (float(point), price)
    means = defaultdict(list)
    for (n, m, b), d in ou.items():
        if "Over" in d and "Under" in d and d["Over"][0] == d["Under"][0]:
            po, pu = implied(d["Over"][1]), implied(d["Under"][1])
            means[(n, m)].append(poisson_mean(po / (po + pu), d["Over"][0]))
    out = {}
    for n in set(lines) | set(tds):
        med = {m: float(np.median(v)) for m, v in lines[n].items()}
        for m in PRICED_COUNTS:
            if means.get((n, m)):
                med[m] = float(np.mean(means[(n, m)]))
        td = float(np.mean(tds[n])) * TD_DEVIG if tds.get(n) else 0.0
        out[n] = (med, td)
    return out


def started_event(ev: dict, now: dt.datetime) -> bool:
    t = ev.get("commence_time")
    if not t:
        return False
    try:
        return dt.datetime.fromisoformat(str(t).replace("Z", "+00:00")) <= now
    except ValueError:
        return False


def from_api(key: str, slate_games: list[dict], as_of: str | None = None):
    """Per-event player props for the slate's games. Returns ({norm_name: (lines, td_prob)}, {norm_name: team}).
    as_of = ISO UTC time: read The Odds API's historical snapshot instead of live lines (restores a lost pull)."""
    events, remaining, _ = api_get("events", {"apiKey": key}, as_of)
    want = {(g["home_team"], g["away_team"]): g for g in slate_games}
    picked = []
    for ev in events:
        h, a = NAME_TO_ABBR.get(ev["home_team"]), NAME_TO_ABBR.get(ev["away_team"])
        if (h, a) in want:
            picked.append((ev, h, a))
    print(f"  {len(picked)} of {len(events)} events match the slate · requests remaining: {remaining}")
    need = len(picked) * len(MARKETS) * (10 if as_of else 1) + 20
    if remaining is not None and int(remaining) < need:
        raise SystemExit(f"not enough Odds API credits left ({remaining}) for {len(picked)} events x {len(MARKETS)} markets"
                         + (" at historical rates (~10x)" if as_of else ""))
    outcomes, team_of = [], {}
    from_api.team_of = team_of
    from_api.failed = []
    from_api.raw = []
    now = dt.datetime.now(dt.timezone.utc)
    done = 0
    for ev, h, a in picked:
        if not as_of and started_event(ev, now):
            # live lines for a game in progress are in-game lines, not a projection (same rule as jobs/odds.py)
            print(f"  {a}@{h}: already kicked off - skipped")
            continue
        try:
            data, remaining, used = api_get(f"events/{ev['id']}/odds",
                                            {"apiKey": key, "bookmakers": PROPS_BOOKS, "markets": ",".join(MARKETS), "oddsFormat": "american"}, as_of)
        except Exception as e:
            # one game's request failing used to throw away every game already fetched
            from_api.failed.append(f"{a}@{h}")
            print(f"  {a}@{h}: FAILED ({why(e)})")
            continue
        done += 1
        n_out = 0
        for book in data.get("bookmakers", []):
            for m in book.get("markets", []):
                for o in m.get("outcomes", []):
                    outcomes.append((o.get("description", ""), m["key"], o.get("name"), o.get("price"), o.get("point"), book.get("key")))
                    team_of.setdefault(norm_name(o.get("description", "")), set()).update((h, a))
                    from_api.raw.append([ev.get("id"), f"{a}@{h}"] + list(outcomes[-1]))
                    n_out += 1
        print(f"  {a}@{h}: {n_out} outcomes from {len(data.get('bookmakers', []))} books · remaining {remaining}")
    if from_api.failed and not done:
        raise RuntimeError(f"every game request failed ({len(from_api.failed)})")
    from_api.team_of = team_of
    return collect(outcomes), team_of
from_api.failed = []
from_api.team_of = {}
from_api.raw = []


def save_raw(slate_key: str, as_of: str | None = None) -> None:
    """Keep the pull's raw outcomes, every book incl. the sharp ones, for the sharp-blend test (props vs actuals).
    data/props_live/nfl/<slate_key>/<UTC stamp>.json.gz: {"pulled": .., "as_of": .., "outcomes": [[event_id, game, player,
    market, label, price, point, book], ...]}. Never fatal."""
    raw = getattr(from_api, "raw", None)
    if not raw or os.environ.get("PYTEST_CURRENT_TEST"):
        return
    try:
        stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%MZ")
        out = Path(__file__).resolve().parent.parent / "data" / "props_live" / "nfl" / slate_key / f"{stamp}.json.gz"
        out.parent.mkdir(parents=True, exist_ok=True)
        with gzip.open(out, "wt", encoding="utf-8") as fh:
            json.dump({"pulled": stamp, "as_of": as_of, "outcomes": raw}, fh)
        books = Counter(r[-1] for r in raw)
        print(f"  raw props saved: {out.relative_to(out.parents[4])} ({len(raw)} outcomes; "
              + ", ".join(f"{b} {n}" for b, n in books.most_common()) + ")")
    except Exception as e:  # noqa: BLE001
        print(f"  raw props not saved: {e}")


def from_file(path: str, week: int | None):
    """Archive CSV: week,game_id,commence_time,home_team,away_team,bookmaker,market,label,player,price,point"""
    opener = gzip.open if path.endswith(".gz") else open
    def gen():
        with opener(path, "rt", encoding="utf-8-sig", newline="") as fh:
            for r in csv.DictReader(fh):
                if week is not None and int(r["week"]) != week:
                    continue
                yield r["player"], r["market"], r["label"], r["price"], r.get("point"), r.get("bookmaker")
    return collect(gen()), {}


def merge_kalshi(props: dict, games: list[dict]) -> dict:
    """Add Kalshi's implied lines (jobs/kalshi.py) for the slate's Sunday. A player's line per market = the mean of the
    sportsbook median and the Kalshi median where both exist, else whichever exists; TD prob likewise."""
    from kalshi import kalshi_lines
    merge_kalshi.last = set()
    merge_kalshi.teams = {}
    days = Counter(str(g.get("gameday"))[:10] for g in games if g.get("gameday"))
    if not days:
        return props
    day = dt.date.fromisoformat(days.most_common(1)[0][0])
    try:
        kal = kalshi_lines(day, verbose=True, games={frozenset((g["home_team"], g["away_team"])) for g in games
                                                    if g.get("home_team") and g.get("away_team")} or None)
    except Exception as e:
        print(f"  kalshi failed: {e}")
        return props
    out = {n: (dict(lines), td) for n, (lines, td) in props.items()}
    for n, rec in kal.items():
        lines, td = out.get(n, ({}, 0.0))
        for m, v in rec["lines"].items():
            lines[m] = (lines[m] + v) / 2 if m in lines else v
        if rec.get("td") is not None:
            td = (td + rec["td"]) / 2 if n in props and props[n][1] else rec["td"]
        out[n] = (lines, td)
    print(f"  kalshi {day}: {len(kal)} players ({sum(1 for n in kal if n in props)} also at the books)")
    merge_kalshi.last = set(kal)
    merge_kalshi.teams = {n: r.get("team") for n, r in kal.items() if r.get("team")}
    return out


# ------------------------------------------------------------------ main
FORCE_KEEP_SHARE = 0.75  # --force: a clean pull with fewer sportsbook rows than this share of the stored ones is not written
FORCE_RETRY_WAIT = 30    # --force: seconds before its one retry of a pull that errored
THIN_SHARE = 0.6        # --ensure: today's sportsbook rows at or above this share of the threshold = a pull that worked but was thin
THIN_WAIT_MIN = 100     # ... and is not bought again for this long (7:00 thin -> the 9:00 run retries, the 10:00 run does not)


def _canon(t) -> str:
    from kalshi import norm_team_nfl
    return norm_team_nfl(str(t or ""))


# First names the sportsbooks and DraftKings spell differently for the same player (12/31: the books' "Matthew Hibner" was
# DraftKings' "Matt Hibner", so his sportsbook lines were thrown away). Each set is one name.
SAME_FIRST = [set(x.split()) for x in (
    "matt matthew", "mike michael", "chris christopher", "josh joshua", "zach zachary zack zac", "cam cameron", "nick nicholas",
    "will william", "rob robert bob bobby robbie", "ben benjamin", "dan daniel danny", "joe joseph joey", "tom thomas tommy",
    "tony anthony", "alex alexander", "andy andrew drew", "greg gregory", "jeff jeffrey", "ken kenneth kenny", "jon jonathan",
    "nate nathan nathaniel", "sam samuel", "tim timothy", "dave david", "jake jacob", "gabe gabriel", "pat patrick", "ty tyler",
    "steve steven stephen", "ed eddie edward", "jim james jimmy", "rich richard ricky", "theo theodore", "mitch mitchell")]


def same_player_name(a: str, b: str) -> bool:
    """Two normalized names that differ only in how the first name is written ('matthew hibner', 'matt hibner')."""
    x, y = a.split(), b.split()
    return len(x) > 1 and len(y) > 1 and x[1:] == y[1:] and any(x[0] in g and y[0] in g for g in SAME_FIRST)


def slate_names(names, idx: dict, teams: dict) -> dict:
    """{props name: slate name} for names that are not on the slate as written. Used only when exactly one slate player
    fits and the source's team (or the event's two teams) includes his, so a guess can never move a line to someone else."""
    out = {}
    for n in names:
        t = teams.get(n)
        if n in idx or not t:
            continue
        ok = {_canon(x) for x in ({t} if isinstance(t, str) else t)}
        fits = [(k, c) for k, cs in idx.items() if same_player_name(n, k) for c in cs]
        if len(fits) == 1 and _canon(fits[0][1]["team"]) in ok:
            out[n] = fits[0][0]
    taken = Counter(out.values())
    return {n: k for n, k in out.items() if taken[k] == 1}


def rename(d: dict, names: dict) -> dict:
    """Keys of d renamed by names; a slate name that already has its own entry keeps it."""
    return {**{names[n]: v for n, v in d.items() if n in names}, **{n: v for n, v in d.items() if n not in names}}


def pick_candidate(name: str, cands: list[dict], book_teams=None, kal_team=None):
    """The one slate player a props line belongs to, or (None, reason).

    A line used to go to cands[0], the first slate player with that name, with no team check: two slate players with the
    same name (or a sportsbook line and a Kalshi line for different players merged under one name) could hand one
    player's line to the other. The sportsbook event's teams and the Kalshi ticker's team must agree with the player."""
    allowed = None
    if book_teams:
        allowed = {_canon(t) for t in book_teams}
    if kal_team:
        k = {_canon(kal_team)}
        allowed = k if allowed is None else allowed & k
        if not allowed:
            return None, f"sportsbook game {sorted(_canon(t) for t in book_teams)} and Kalshi team {kal_team} disagree"
    ok = [c for c in cands if allowed is None or _canon(c.get("team")) in allowed]
    if not ok:
        return None, f"slate player(s) on {sorted({c.get('team') for c in cands})}, props for {sorted(allowed)}"
    ids = {c.get("site_player_id") for c in ok}
    if len(ids) > 1:
        return None, f"{len(ids)} slate players named {name} ({', '.join(sorted(str(c.get('team')) for c in ok))}) - can't tell whose line it is"
    return ok[0], ""


def min_book_props(n_games: int) -> int:
    """The Sunday build's sportsbook-rows threshold (jobs/preflight.py owns the rule)."""
    try:
        from preflight import min_book_props as f
        return f(n_games)
    except Exception:
        return int(-(-12.5 * n_games // 1)) if n_games else 150


def et_midnight(now: dt.datetime) -> dt.datetime:
    from zoneinfo import ZoneInfo
    et = now.astimezone(ZoneInfo("America/New_York"))
    return et.replace(hour=0, minute=0, second=0, microsecond=0).astimezone(dt.timezone.utc)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--slate-key")
    ap.add_argument("--file", help="archive props CSV instead of the API")
    ap.add_argument("--week", type=int, help="week filter for --file")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--force", action="store_true", help="refetch even if props for this slate are < 6 h old")
    ap.add_argument("--as-of", help="restore a lost pull: ISO UTC time of the snapshot to read from The Odds API's historical "
                                    "endpoint (e.g. 2026-09-27T11:00:00Z = Sun 7 AM ET). Sportsbooks only (no Kalshi history), "
                                    "implies --force, costs ~10x a live pull (~800 credits for 13 games). updated_at is set to that time.")
    ap.add_argument("--no-qb-gap", action="store_true", help="skip the QB SaberSim-gap adjustment (jobs/qbgap.py; on by default since 9/29)")
    ap.add_argument("--source", choices=["odds", "kalshi", "both"], default="odds",
                    help="odds = The Odds API sportsbooks (needs ODDS_API_KEY, ~84 credits); kalshi = Kalshi player ladders "
                         "(free, no key); both = average the two where both exist. The workflows call --source kalshi on every "
                         "refresh and --source both on Sunday 7 AM.")
    ap.add_argument("--ensure", action="store_true",
                    help="Sunday mornings: make sure today's sportsbook props are in. Does nothing (0 credits) when today's "
                         "sportsbook rows already meet the build's threshold; otherwise pulls, retrying a failed pull. "
                         "Exit code 1 if the slate is still short afterwards.")
    ap.add_argument("--retries", type=int, default=2, help="with --ensure: extra tries of a sportsbook pull that errored (default 2)")
    ap.add_argument("--retry-wait", type=int, default=180, help="with --ensure: seconds between those tries (default 180)")
    args = ap.parse_args()
    if args.as_of:
        args.force = True
        if args.source != "odds":
            print("--as-of reads sportsbook history only; using --source odds")
            args.source = "odds"
        if not args.as_of.endswith("Z") and "+" not in args.as_of:
            args.as_of += "Z"

    client = get_client(need_write=not args.dry_run)
    q = client.table("slates").select("*")
    q = q.eq("slate_key", args.slate_key) if args.slate_key else q.order("imported_at", desc=True).limit(1)
    slates = q.execute().data
    if not slates:
        raise SystemExit("no slate")
    slate = slates[0]
    sal = fetch_all(client.table("slate_salaries").select("site_player_id,player_id,player_name,position,team,salary")
                    .eq("slate_id", slate["slate_id"]), order="site_player_id")
    idx = defaultdict(list)
    for s in sal:
        idx[norm_name(s["player_name"])].append(s)
    slate_games = fetch_all(client.table("games").select("game_id,season,week,home_team,away_team,gameday,spread_line,total_line,roof,forecast_wind")
                            .in_("game_id", list(slate.get("game_ids") or [])), order="game_id")
    need = old_books = 0
    book_err = None
    if not args.file:
        # Once the slate has kicked off, lines move on in-game action and settled Kalshi ladders parse to nothing:
        # a refresh then wiped the 7 AM sportsbook props (week 3, 9/27). Props are frozen from the first kickoff.
        # --force no longer lifts this for a LIVE pull: GitHub's own schedule re-ran the 7 AM job 5-7 hours late with
        # --force and replaced the pregame props with in-game lines (11/29, 2:05 PM ET), paying for them again.
        # Only --as-of (a pregame snapshot from history) may write to a started slate.
        if slate_started(client, slate) and not args.as_of:
            print(f"{slate['slate_key']} has started — props frozen (a live pull would store in-game lines; "
                  f"use --as-of <pregame time> to restore a snapshot)")
            return 0
        existing = client.table("slate_projections").select("updated_at,components").eq("slate_id", slate["slate_id"]).eq("method", "props").execute().data
        stamp = lambda r: dt.datetime.fromisoformat(r["updated_at"].replace("Z", "+00:00"))
        is_book = lambda r: "odds" in ((r.get("components") or {}).get("src") or [])
        old_books = sum(is_book(r) for r in existing)
        need = min_book_props(len(slate_games))
        if args.ensure:
            if args.source == "odds":
                args.source = "both"
            now = dt.datetime.now(dt.timezone.utc)
            today = [stamp(r) for r in existing if is_book(r) and stamp(r) >= et_midnight(now)]
            if len(today) >= need:
                print(f"{len(today)} sportsbook props from today already stored for {slate['slate_key']} (need {need}) — nothing to pull")
                return 0
            # A pull that worked but came back thin (books post some lines late) is not bought again straight away.
            if len(today) >= THIN_SHARE * need and now - max(today) < dt.timedelta(minutes=THIN_WAIT_MIN):
                print(f"{len(today)} sportsbook props from {int((now - max(today)).total_seconds() // 60)} min ago, short of {need} — "
                      f"not buying the same thin market again within {THIN_WAIT_MIN} min")
                return 1
            print(f"{len(today)} sportsbook props from today for {slate['slate_key']}, need {need} — pulling")
        elif existing and not args.force:
            newest = max(stamp(r) for r in existing)
            age = dt.datetime.now(dt.timezone.utc) - newest
            if age < dt.timedelta(hours=6):
                print(f"props for {slate['slate_key']} are {age.seconds // 60} min old — skipping (use --force)")
                return 0
            if args.source == "kalshi" and old_books:
                print(f"{old_books} sportsbook props already stored for {slate['slate_key']} — a Kalshi-only refresh would replace them; skipping (use --force)")
                return 0
        games = slate_games
        props = {}
        if args.source in ("odds", "both"):
            key = os.environ.get("ODDS_API_KEY")
            if not key:
                print("ODDS_API_KEY not set — no sportsbook props")
            else:
                # --force (the 11:35 AM re-pull before the Sunday rebuild) gets one quick second try; --ensure keeps its own
                tries = 1 + (max(0, args.retries) if args.ensure else 1 if args.force and not args.as_of else 0)
                wait = args.retry_wait if args.ensure else min(args.retry_wait, FORCE_RETRY_WAIT)
                for t in range(tries):
                    got, err, again = {}, None, True
                    try:
                        got, _ = from_api(key, games, args.as_of)
                        if not args.dry_run:
                            save_raw(slate["slate_key"], args.as_of)
                        if from_api.failed:
                            err = f"{len(from_api.failed)} game(s) failed: {', '.join(from_api.failed)}"
                    except SystemExit as e:
                        err, again = str(e), False            # out of credits: asking again cannot help
                    except urllib.error.HTTPError as e:
                        err, again = why(e), e.code in RETRY_HTTP   # 401 = bad or empty key
                    except Exception as e:
                        err = why(e)
                    if len(got) > len(props):
                        props = got
                    book_err = err
                    if not err:
                        break
                    print(f"  sportsbook pull {t + 1} of {tries}: {err}")
                    if not again or t == tries - 1:
                        break
                    print(f"  trying the sportsbook pull again in {wait}s")
                    time.sleep(wait)
        book_teams = dict(getattr(from_api, "team_of", {}) or {})
        alias = slate_names(props, idx, book_teams)          # before the Kalshi merge, so both sources meet under one name
        if alias:
            print("  matched by nickname: " + ", ".join(f"{n} -> {k}" for n, k in sorted(alias.items())))
            props, book_teams = rename(props, alias), rename(book_teams, alias)
        odds_names = set(props)
        kal_names = set()
        if args.source in ("kalshi", "both"):
            props = merge_kalshi(props, games)
            kal_names = set(getattr(merge_kalshi, "last", set()))
            kt = dict(getattr(merge_kalshi, "teams", {}) or {})
            alias = slate_names(kal_names, idx, kt)           # a Kalshi-only spelling; if the books already filled the slate name, that one stays
            if alias:
                print("  matched by nickname (Kalshi): " + ", ".join(f"{n} -> {k}" for n, k in sorted(alias.items())))
                kal_names = {alias.get(n, n) for n in kal_names if alias.get(n) not in props}
                props, merge_kalshi.teams = rename(props, alias), rename(kt, alias)
        if not props:
            print("no props from any source")
            return 1 if args.ensure else 0
    else:
        props, _ = from_file(args.file, args.week)
        odds_names, kal_names = set(props), set()
        book_teams = {}

    qb_ctx, qb_hist = {}, {}
    if not args.no_qb_gap:
        try:
            from qbgap import game_context, qb_history
            qb_ctx = game_context(slate_games)
            season = slate.get("season") or (slate_games[0]["season"] if slate_games else None)
            week = slate.get("week") or (slate_games[0]["week"] if slate_games else None)
            qb_hist = qb_history(client, [s["player_id"] for s in sal if s["position"] == "QB" and s.get("player_id")], int(season), int(week))
        except Exception as e:
            print(f"  QB gap context unavailable ({e}) — QBs get the plain props projection")
            args.no_qb_gap = True
    out, matched, unmatched, partial = [], 0, [], 0
    shadow = []   # partial players: stored as method "props_partial" for a shadow grade only (no live use)
    now_iso = args.as_of.replace("Z", "+00:00") if args.as_of else dt.datetime.now(dt.timezone.utc).isoformat()
    kal_teams = dict(getattr(merge_kalshi, "teams", {}) or {}) if kal_names else {}
    guard = []      # props names held back: wrong team, or more than one slate player could own the line
    for n, (lines, td) in props.items():
        cands = idx.get(n)
        if not cands:
            unmatched.append(n)
            continue
        c, why_not = pick_candidate(n, cands, book_teams.get(n), kal_teams.get(n))
        if c is None:
            guard.append(f"{n}: {why_not}")
            continue
        if c["position"] not in CALIB:
            continue
        if not complete(c["position"], lines):
            partial += 1
            shadow.append(partial_row(slate, c, lines, td, [x for x, names in (("odds", odds_names), ("kalshi", kal_names)) if n in names], now_iso))
            continue
        lines = fill_receiving(c["position"], lines)
        raw = raw_points(lines, td)
        mean, gap = calibrated(c["position"], raw), 0.0
        if c["position"] == "QB" and not args.no_qb_gap:
            from qbgap import qb_gap
            g = qb_ctx.get(c["team"], {}); h = qb_hist.get(c.get("player_id"), {})
            gap = qb_gap(raw, float(c["salary"] or 0), implied=g.get("implied"), spread=g.get("spread"), home=g.get("home"), dome=g.get("dome"),
                         wind=g.get("wind"), rush_yds_line=lines.get("player_rush_yds"), rush_yds_avg=h.get("rush_yds_avg"),
                         int_rate=h.get("int_rate"), games_this=h.get("games_this"))
            mean = max(0.0, mean + gap)
        out.append({"slate_id": slate["slate_id"], "site_player_id": c["site_player_id"], "player_id": c["player_id"],
                    "player_name": c["player_name"], "position": c["position"], "team": c["team"], "salary": c["salary"],
                    "method": "props", "mean": round(mean, 2), "median": round(raw, 2),
                    "components": {"lines": {k.replace("player_", ""): v for k, v in lines.items()}, "td_prob": round(td, 3), "raw": round(raw, 2),
                                   **({"qb_gap": round(gap, 2)} if c["position"] == "QB" and not args.no_qb_gap else {}),
                                   "src": [x for x, names in (("odds", odds_names), ("kalshi", kal_names)) if n in names]},
                    "updated_at": (args.as_of.replace("Z", "+00:00") if args.as_of else dt.datetime.now(dt.timezone.utc).isoformat())})
        matched += 1
    if guard:
        print(f"  GUARD: {len(guard)} props lines not used (team check): " + "; ".join(guard[:12]))
    print(f"{slate['slate_key']}: {matched} players with complete props, {partial} skipped (core markets not posted yet), "
          f"{len(unmatched)} names not on the slate" + (f" (e.g. {', '.join(unmatched[:6])})" if unmatched else ""))
    if matched < 60:
        print("  WARNING: few complete props — books post receiving lines late in the week; the builder uses the sim for everyone else")
    top = sorted(out, key=lambda r: -r["mean"])[:12]
    for r in top:
        gtxt = f", gap {r['components']['qb_gap']:+.2f}" if "qb_gap" in r["components"] else ""
        print(f"   {r['position']:3} {r['player_name']:<24} ${r['salary']:<6} props {r['mean']:5.1f}  (raw {r['median']:5.1f}, TD {r['components']['td_prob']:.2f}{gtxt})")
    new_books = sum("odds" in r["components"]["src"] for r in out)
    if args.dry_run:
        print("dry run — no writes")
        return 0
    if not out:
        print("nothing to write — keeping the stored props")
        return 1 if args.ensure else 0
    # A sportsbook pull that failed still returns Kalshi rows. Writing them used to replace good sportsbook props with
    # Kalshi-only rows (11/15 and 11/22: the 8:27 / 9:34 AM pulls were overwritten by the late backup run).
    # --force used to skip this check, so a forced re-pull that errored or came back thin (the 11:35 AM pull before the
    # Sunday rebuild) deleted the good morning props and stored Kalshi-only rows. A forced pull may still store slightly
    # fewer rows (scratched players lose their lines), but not an errored pull and not a much smaller one.
    if not args.file and not args.as_of and args.source in ("odds", "both") and new_books < old_books and (
            not args.force or book_err or new_books < FORCE_KEEP_SHARE * old_books):
        print(f"this pull has {new_books} sportsbook rows, {old_books} are stored"
              + (f" ({book_err})" if book_err else "") + " — keeping the stored props")
        return 1
    client.table("slate_projections").delete().eq("slate_id", slate["slate_id"]).eq("method", "props").execute()
    for batch in chunked(out):
        client.table("slate_projections").insert(batch).execute()
    print(f"done — {len(out)} props projections for {slate['slate_key']} ({new_books} sportsbook-sourced)")
    try:
        client.table("slate_projections").delete().eq("slate_id", slate["slate_id"]).eq("method", "props_partial").execute()
        for batch in chunked(shadow):
            client.table("slate_projections").insert(batch).execute()
        print(f"  {len(shadow)} partial-market players stored as props_partial (shadow only, not used by the builder)")
    except Exception as e:
        print(f"  props_partial shadow rows not stored ({why(e)})")
    if args.ensure and new_books < need:
        print(f"STILL SHORT: {new_books} sportsbook rows, the Sunday build needs {need}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main() or 0)
