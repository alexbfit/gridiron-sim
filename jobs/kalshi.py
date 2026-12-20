"""
Kalshi NFL player markets -> prop-style lines (free public API, no key, no credits).

Kalshi lists player yardage / reception / TD markets as LADDERS — "Amon-Ra St. Brown: 70+ receiving yards"
at 40, 50, 60 ... 160 — each a binary market with a two-sided quote. The mid of yes bid/ask is the market's
probability that the player clears that threshold, so a ladder is a survival curve S(t) = P(X >= t):

  * yards / receptions / passing TDs: the MEDIAN is where S crosses 0.5 (interpolated), which is what a
    sportsbook "line" is; props.py then treats it like one more book's line.
  * touchdowns (KXNFLTD "1+ touchdowns"): the mid IS the anytime-TD probability (no vig to strip).

Series used: KXNFLPASSYDS, KXNFLPASSTDS, KXNFLRSHYDS, KXNFLRECYDS, KXNFLREC, KXNFLTD. Public endpoint
GET https://api.elections.kalshi.com/trade-api/v2/markets?series_ticker=...&status=open (rate-limited:
~1 request/second, paginated by cursor). Markets are posted Tuesday/Wednesday for Sunday, so this can run
on every refresh, not just Sunday morning.

  python jobs/kalshi.py 2026-09-27          # print the implied lines for that gameday (debug)
"""
from __future__ import annotations

import datetime as dt
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

from common import norm_name

API = "https://api.elections.kalshi.com/trade-api/v2/markets"
SERIES = {                      # kalshi series -> the market key props.py uses
    "KXNFLPASSYDS": "player_pass_yds",
    "KXNFLPASSTDS": "player_pass_tds",
    "KXNFLRSHYDS": "player_rush_yds",
    "KXNFLRECYDS": "player_reception_yds",
    "KXNFLREC": "player_receptions",
    "KXNFLTD": "anytime_td",
}
MAX_SPREAD = 0.25               # ignore quotes wider than this (no real market)
COUNT_MARKETS = {"player_pass_tds", "player_receptions"}   # integer stats: quoted book-style as k - 0.5
MONTHS = {m: i for i, m in enumerate(["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"], 1)}


def _get(params: dict, tries: int = 5) -> dict:
    q = urllib.parse.urlencode(params)
    for attempt in range(tries):
        try:
            with urllib.request.urlopen(f"{API}?{q}", timeout=60) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code != 429 or attempt == tries - 1:
                raise
            time.sleep(2.0 * (attempt + 1))
        except Exception:
            if attempt == tries - 1:
                raise
            time.sleep(2.0 * (attempt + 1))


def fetch_series(series: str) -> list[dict]:
    out, cursor = [], None
    while True:
        params = {"series_ticker": series, "status": "open", "limit": 1000}
        if cursor:
            params["cursor"] = cursor
        d = _get(params)
        out += d.get("markets", [])
        cursor = d.get("cursor")
        time.sleep(0.8)
        if not cursor:
            return out


def event_date(event_ticker: str) -> dt.date | None:
    m = re.search(r"-(\d{2})([A-Z]{3})(\d{2})", event_ticker)
    if not m:
        return None
    try:                                     # "-26ABC40" in some other ticker shape is not a date: skip it, don't crash the pull
        return dt.date(2000 + int(m.group(1)), MONTHS[m.group(2)], int(m.group(3)))
    except (KeyError, ValueError):
        return None


# Team codes Kalshi uses in tickers ("KXNBAPTS-26DEC16LALMIN-LALLDONCIC77-70": event LAL vs MIN, player on LAL;
# "KXNFLTD-26DEC21NEKC-NERSTEVENSON38-1": event NE vs KC, player on NE). Variants are listed so a split never fails on
# an unexpected spelling; TICKER_CANON maps them to the spelling our DK files use (NBA: props_nba's GS/NO/NY/SA/PHO,
# NFL: DK's JAX/LAR/WAS).
KALSHI_CODES = {
    "NBA": {"ATL", "BOS", "BKN", "BRK", "CHA", "CHO", "CHI", "CLE", "DAL", "DEN", "DET", "GSW", "GS", "HOU", "IND", "LAC",
            "LAL", "MEM", "MIA", "MIL", "MIN", "NOP", "NO", "NYK", "NY", "OKC", "ORL", "PHI", "PHX", "PHO", "POR", "SAC",
            "SAS", "SA", "TOR", "UTA", "UTAH", "WAS", "WSH"},
    "NFL": {"ARI", "ARZ", "ATL", "BAL", "BUF", "CAR", "CHI", "CIN", "CLE", "DAL", "DEN", "DET", "GB", "HOU", "IND", "JAC",
            "JAX", "KC", "LA", "LAR", "LAC", "LV", "MIA", "MIN", "NE", "NO", "NYG", "NYJ", "PHI", "PIT", "SEA", "SF", "TB",
            "TEN", "WAS", "WSH"},
}
TICKER_CANON = {
    "NBA": {"BRK": "BKN", "CHO": "CHA", "GSW": "GS", "NOP": "NO", "NYK": "NY", "PHX": "PHO", "SAS": "SA", "UTAH": "UTA", "WSH": "WAS"},
    "NFL": {"ARZ": "ARI", "JAC": "JAX", "LA": "LAR", "WSH": "WAS"},
}


def ticker_teams(mk: dict, league: str) -> tuple[str | None, frozenset | None]:
    """(player's team, frozenset of the event's two teams) from a Kalshi player market, in TICKER_CANON spelling.
    (None, None) when the ticker can't be read: callers then keep the market but can't check its team."""
    codes, canon = KALSHI_CODES[league], TICKER_CANON[league]
    ev = mk.get("event_ticker") or ""
    m = re.match(r"^[A-Z0-9]+-\d{2}[A-Z]{3}\d{2}([A-Z]+)$", ev)
    if not m:
        return None, None
    pair = m.group(1)
    splits = [(pair[:i], pair[i:]) for i in range(2, len(pair) - 1) if pair[:i] in codes and pair[i:] in codes]
    if len(splits) != 1:
        return None, None
    a, b = splits[0]
    game = frozenset((canon.get(a, a), canon.get(b, b)))
    parts = (mk.get("ticker") or "").split("-")
    seg = parts[2] if len(parts) >= 4 else ""
    hit = sorted((c for c in (a, b) if seg.startswith(c) and seg[len(c):len(c) + 1].isalpha()), key=len, reverse=True)
    # "LALLDONCIC" starts with LAL (and with LA if LA were the other team): take the longest code that leaves a name
    team = canon.get(hit[0], hit[0]) if len(hit) == 1 or (len(hit) > 1 and len(hit[0]) > len(hit[1])) else None
    return team, game


def mid(mk: dict) -> float | None:
    try:
        b, a = float(mk["yes_bid_dollars"]), float(mk["yes_ask_dollars"])
    except (KeyError, TypeError, ValueError):
        return None
    if b <= 0 or a >= 1 or a - b > MAX_SPREAD:
        return None
    return (a + b) / 2


def median_from_ladder(points: list[tuple[float, float]]) -> float | None:
    """points = [(threshold, P(X >= threshold))] -> the value where the survival curve crosses 0.5.
    Thresholds are the market's "t+" integers (floor_strike + 0.5)."""
    pts = sorted(points)
    if len(pts) < 2:
        return None
    if pts[0][1] < 0.5:                                    # median below the lowest rung: S(0) = 1
        t1, p1 = pts[0]
        return t1 * (1 - 0.5) / max(1 - p1, 1e-6)
    for (t0, p0), (t1, p1) in zip(pts, pts[1:]):
        if p0 >= 0.5 >= p1:
            if p0 == p1:
                return (t0 + t1) / 2
            return t0 + (t1 - t0) * (p0 - 0.5) / (p0 - p1)
    return pts[-1][0]                                      # still above 0.5 at the top rung


def _pois_ge(lam: float, k: int) -> float:
    """P(X >= k) for X ~ Poisson(lam)."""
    term, cdf = pow(2.718281828459045, -lam), 0.0
    for i in range(k):
        if i:
            term *= lam / i
        cdf += term
    return 1.0 - cdf


def poisson_fit(ladder: list[tuple[int, float]]) -> float:
    """Poisson mean whose P(X >= k) best matches an integer ladder [(k, p)] (least squares, grid 0.02 then 0.001)."""
    def err(lam):
        return sum((_pois_ge(lam, k) - p) ** 2 for k, p in ladder)
    best = min((x / 50 for x in range(1, 751)), key=err)
    return min((best + d / 1000 for d in range(-20, 21) if best + d / 1000 > 0), key=err)


def norm_team_nfl(t: str) -> str:
    """DK / nflverse / Kalshi NFL spelling -> the TICKER_CANON one (JAX, LAR, WAS, ARI)."""
    t = (t or "").strip().upper()
    return {"JAC": "JAX", "LA": "LAR", "WSH": "WAS", "ARZ": "ARI", "OAK": "LV", "SD": "LAC", "STL": "LAR"}.get(t, t)


def kalshi_lines(gameday: dt.date, verbose: bool = False, games: set | None = None) -> dict:
    """{norm_name: {"lines": {market: median}, "td": prob or None, "n_markets": k, "team": DK abbr or None}} for games
    on `gameday`. games = {frozenset({team, team})} in DK spelling: markets of any other game that day (Sunday night,
    the early window of a main slate's day) are dropped, so an off-slate player can't lend his line to a same-named
    slate player. A ticker that can't be read is kept (team None)."""
    ladders: dict[tuple[str, str], list] = {}
    teams: dict[str, set] = {}
    counts, off = {}, 0
    want = {frozenset(norm_team_nfl(t) for t in g) for g in games} if games else None
    for series, market in SERIES.items():
        try:
            mks = fetch_series(series)
        except Exception as e:
            print(f"  kalshi {series}: {e}")
            continue
        n = 0
        for mk in mks:
            if event_date(mk.get("event_ticker", "")) != gameday:
                continue
            title = mk.get("title") or ""
            name = title.split(":")[0].strip() if ":" in title else None
            p = mid(mk)
            if not name or p is None or mk.get("floor_strike") is None:
                continue
            team, game = ticker_teams(mk, "NFL")
            if want is not None and game is not None and game not in want:
                off += 1
                continue
            teams.setdefault(norm_name(name), set()).add(team)
            thr = float(mk["floor_strike"]) + 0.5
            ladders.setdefault((norm_name(name), market), []).append((thr, p))
            n += 1
        counts[series] = n
    if verbose:
        print("  kalshi markets on the slate: " + ", ".join(f"{k} {v}" for k, v in counts.items())
              + (f"; {off} markets of other games that day dropped" if off else ""))
    out: dict[str, dict] = {}
    for (n, market), pts in ladders.items():
        ts = (teams.get(n) or set()) - {None}
        rec = out.setdefault(n, {"lines": {}, "td": None, "n_markets": 0, "team": next(iter(ts)) if len(ts) == 1 else None})
        if market == "anytime_td":
            one = [p for t, p in pts if abs(t - 1.0) < 0.01]
            if one:
                rec["td"] = one[0]; rec["n_markets"] += 1
            continue
        if market in COUNT_MARKETS:
            # integer stat (pass TDs, receptions): use the MEAN, like props.py does from sportsbook prices.
            # Complete ladder (starts at 1+ or at a rung >= 85%, top rung <= 15%, no gaps): E[X] = sum_k P(X >= k).
            # Otherwise: the Poisson mean that best fits the listed rungs (least squares on P(X >= k)).
            lad = sorted((int(round(t_)), p_) for t_, p_ in pts)
            kmin = lad[0][0]
            if (kmin >= 1 and (kmin == 1 or lad[0][1] >= 0.85) and lad[-1][1] <= 0.15
                    and all(b[0] == a[0] + 1 for a, b in zip(lad, lad[1:]))):
                med = (kmin - 1) + sum(p_ for _, p_ in lad)
            elif kmin >= 1:
                med = poisson_fit(lad)
            else:
                k, p = min(pts, key=lambda tp: abs(tp[1] - 0.5))
                med = k - 0.5
        else:
            med = median_from_ladder(pts)
        if med is not None:
            rec["lines"][market] = round(med, 2); rec["n_markets"] += 1
    return out


if __name__ == "__main__":
    day = dt.date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else dt.date.today()
    res = kalshi_lines(day, verbose=True)
    print(f"{len(res)} players with Kalshi markets on {day}")
    for n, r in sorted(res.items(), key=lambda kv: -kv[1]["n_markets"])[:25]:
        print(f"  {n:<24} td {r['td'] if r['td'] is not None else '-':>5}  " + ", ".join(f"{k.replace('player_', '')}={v:g}" for k, v in r["lines"].items()))
