"""NBA DraftKings projections from player props (The Odds API + Kalshi) -> the projections CSV build_lineups_sport.py reads.

    python jobs/sports/props_nba.py --dk data/slates/DKSalaries_NBA_2026-10-21.csv --out data/sports/nba/2026-10-21/projections.csv
    python jobs/sports/props_nba.py --dk DK.csv --props-json fixture.json --out proj.csv       # offline (tests, replays)
    python jobs/sports/props_nba.py --dk DK.csv --no-odds-api --out proj.csv                   # Kalshi only (free)

SOURCES
  The Odds API  (env ODDS_API_KEY; sport basketball_nba): one call to /events (free) and ONE per slate game to
                /events/<id>/odds with the markets below (cost = markets x regions = 6 credits per game, ~60 per
                10-game slate; --markets can change the list and --max-games caps the spend). Without a key the step is skipped and only Kalshi is used.
  Kalshi        (free, no key): player ladders "Jalen Brunson: 25+ points" in series KXNBAPTS, KXNBAREB, KXNBAAST,
                KXNBA3PT, KXNBASTL, KXNBABLK, KXNBAPRA (also KXNBA2D / KXNBA3D double/triple-double yes-no markets,
                read for a sanity print only). jobs/kalshi.py's ladder math (survival-curve median, Poisson fit for
                integer ladders) is reused as-is.

LINES -> MEANS (per stat)
  A sportsbook line is the MEDIAN; DK scores the MEAN. For every stat the median point across books is shifted by the
  Over/Under prices (a juiced Over means the books' median sits above the point): mean0 = point + sd * z(p_over),
  where p_over is the de-vigged over probability averaged over books and sd the stat's own spread (DISP below).
  Then a skew factor turns the median into a mean: counting stats are right-skewed, so mean = median * (1 + SKEW):
  pts +1.5%, reb +3%, ast +4%, 3PM +8%, stl / blk +12%, TO +8% (negative-binomial medians sit below their means by
  roughly these fractions at typical NBA volumes). Low-count stats (3PM, stl, blk, TO) quoted at k.5 with prices
  instead use the Poisson mean implied by the de-vigged over price (props.poisson_mean), like the NFL engine does
  for pass TDs / receptions. Kalshi integer ladders give E[X] = sum_k P(X >= k) directly.

PER-PLAYER MONTE CARLO (DK points, percentiles, DD/TD probability)
  Each stat ~ NegativeBinomial(mean, var = DISP[stat] * mean) (DISP: pts 2.2, reb 1.8, ast 1.7, 3PM 1.35, stl 1.15,
  blk 1.2, TO 1.25 - the quasi-Poisson dispersions of NBA box scores; a 25-ppg player gets sd ~7.4, a 10-ppg one
  ~4.7). The stats share a latent minutes/usage factor through a Gaussian copula: z_stat = RHO[stat] * z_min +
  sqrt(1 - RHO^2) * eps (RHO: pts .55, reb .40, ast .40, 3PM .45, stl .30, blk .30, TO .50), so a big-minutes night
  lifts everything together and double-doubles are correlated events, not independent coin flips.
  DK NBA scoring per draw: pts + 0.5*3PM + 1.25*reb + 1.5*ast + 2*stl + 2*blk - 0.5*TO + 1.5*[>=2 of pts/reb/ast/stl/blk
  at 10+] + 3*[>=3 at 10+]. proj = mean of the draws; p25/50/75/85/95/99 from the same draws. The percentiles are
  therefore the player's OWN distribution; build_lineups_sport.py only falls back to shapes.json when a row has none.

COVERAGE
  A player needs a POINTS line to get a props projection. Missing secondary markets are filled from position-typical
  ratios to points (FILL below, flagged source=props_partial) so a thin book early in the day does not zero a starter.
  Players with no points line get a fallback projection: --fallback-proj (name, proj) CSV if given, else the trained
  box-score model (sports.nba_minutes.fallback_dk: rolling DK points / minutes / usage / starts + DK salary; the plain
  last-10 average over-projected these players by ~35%), only for players who played in their team's most recent game
  (auto_fallback=False / nba_daily --no-box-fallback leaves them out = 0). A no-props player priced $6,000 or more on a
  team whose props are posted gets no projection at all (he is almost always out; listed in the log and in
  projections_info.json under no_props_dropped). Fallback rows carry proj
  only and shapes.json supplies the curve. Props players are 100% props, as in the NFL pipeline.
  The day's raw props (Odds API outcomes, Kalshi and merged means) are saved beside the CSV as props_raw.json, and
  nba_daily writes each earlier slate's actuals.csv (ESPN box + DK points) so projections can be graded later.
  Names are matched to the DK file with common.norm_name (suffixes, accents, punctuation) then name_key (first
  initial + last name). Output rows use the DK file's exact Name so the builder's own join is exact.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import math
import os
import re
import sys
import time
import urllib.parse
import urllib.request
from collections import defaultdict
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import name_key, norm_name  # noqa: E402
from sharp_books import PROPS_BOOKS, shadow_out  # noqa: E402

try:
    sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    import odds_credits   # Q674 credit ledger (info only)
except ImportError:
    odds_credits = None

ET = ZoneInfo("America/New_York")
ODDS_API = "https://api.the-odds-api.com/v4/sports/basketball_nba"
MARKETS = ["player_points", "player_rebounds", "player_assists", "player_threes", "player_blocks", "player_steals"]
# 6 markets x 1 region = 6 credits per game (turnovers and PRA dropped 12/10 to save credits: TO fills from FILL ratios,
# reb/ast are quoted directly). Pass --markets to add them back.
MARKET_STAT = {"player_points": "pts", "player_rebounds": "reb", "player_assists": "ast", "player_threes": "fg3",
               "player_blocks": "blk", "player_steals": "stl", "player_turnovers": "tov", "player_points_rebounds_assists": "pra"}
KALSHI_SERIES = {"KXNBAPTS": "pts", "KXNBAREB": "reb", "KXNBAAST": "ast", "KXNBA3PT": "fg3", "KXNBASTL": "stl", "KXNBABLK": "blk", "KXNBAPRA": "pra"}
KALSHI_EXTRA = {"KXNBA2D": "dd", "KXNBA3D": "td"}
STATS = ["pts", "reb", "ast", "fg3", "stl", "blk", "tov"]
COUNT_STATS = {"fg3", "stl", "blk", "tov"}                 # low counts quoted at k.5: price-implied Poisson mean
SKEW = {"pts": 0.015, "reb": 0.03, "ast": 0.04, "fg3": 0.08, "stl": 0.12, "blk": 0.12, "tov": 0.08, "pra": 0.015}
DISP = {"pts": 2.2, "reb": 1.8, "ast": 1.7, "fg3": 1.35, "stl": 1.15, "blk": 1.2, "tov": 1.25, "pra": 2.6}
RHO = {"pts": 0.55, "reb": 0.40, "ast": 0.40, "fg3": 0.45, "stl": 0.30, "blk": 0.30, "tov": 0.50}
DK = {"pts": 1.0, "fg3": 0.5, "reb": 1.25, "ast": 1.5, "stl": 2.0, "blk": 2.0, "tov": -0.5}
# ratios to points for a missing secondary market, by primary DK position (guards pass, bigs rebound/block)
FILL = {
    "G": {"reb": 0.20, "ast": 0.30, "fg3": 0.10, "stl": 0.055, "blk": 0.02, "tov": 0.11},
    "F": {"reb": 0.32, "ast": 0.16, "fg3": 0.08, "stl": 0.045, "blk": 0.035, "tov": 0.09},
    "C": {"reb": 0.60, "ast": 0.14, "fg3": 0.03, "stl": 0.04, "blk": 0.08, "tov": 0.10},
}
NAME_TO_ABBR = {
    "Atlanta Hawks": "ATL", "Boston Celtics": "BOS", "Brooklyn Nets": "BKN", "Charlotte Hornets": "CHA", "Chicago Bulls": "CHI",
    "Cleveland Cavaliers": "CLE", "Dallas Mavericks": "DAL", "Denver Nuggets": "DEN", "Detroit Pistons": "DET",
    "Golden State Warriors": "GS", "Houston Rockets": "HOU", "Indiana Pacers": "IND", "Los Angeles Clippers": "LAC",
    "LA Clippers": "LAC", "Los Angeles Lakers": "LAL", "Memphis Grizzlies": "MEM", "Miami Heat": "MIA", "Milwaukee Bucks": "MIL",
    "Minnesota Timberwolves": "MIN", "New Orleans Pelicans": "NO", "New York Knicks": "NY", "Oklahoma City Thunder": "OKC",
    "Orlando Magic": "ORL", "Philadelphia 76ers": "PHI", "Phoenix Suns": "PHO", "Portland Trail Blazers": "POR",
    "Sacramento Kings": "SAC", "San Antonio Spurs": "SA", "Toronto Raptors": "TOR", "Utah Jazz": "UTA", "Washington Wizards": "WAS",
}
ABBR_ALIASES = {"GSW": "GS", "NOP": "NO", "NYK": "NY", "SAS": "SA", "PHX": "PHO", "UTAH": "UTA", "BRK": "BKN", "CHO": "CHA", "WSH": "WAS"}
QS = (25, 50, 75, 85, 95, 99)
NO_PROPS_OUT_SALARY = 6000   # a no-props player at this DK salary or more, on a team with props posted, is treated as out
NO_PROPS_OUT_MINUTES = 26    # ...or one who averages this many recent minutes: a regular the books left off is almost always out
RETRY_WAITS = (4, 12)            # seconds before the 2nd / 3rd try of one game's Odds API request (module-level so tests can zero them)
HEADER = ["name", "team", "opp", "pos", "salary", "proj", "p25", "p50", "p75", "p85", "p95", "p99", "p_dd", "p_td",
          "pts", "reb", "ast", "fg3", "stl", "blk", "tov", "n_markets", "source", "minutes"]


# ------------------------------------------------------------------ odds math
def implied(price) -> float:
    p = float(price)
    return 100 / (p + 100) if p > 0 else -p / (-p + 100)


def z_of(p: float) -> float:
    """Inverse standard normal (Acklam's rational approximation; |err| < 1.2e-9) - no scipy in the workflow image."""
    p = min(max(p, 1e-6), 1 - 1e-6)
    a = [-3.969683028665376e+01, 2.209460984245205e+02, -2.759285104469687e+02, 1.383577518672690e+02, -3.066479806614716e+01, 2.506628277459239e+00]
    b = [-5.447609879822406e+01, 1.615858368580409e+02, -1.556989798598866e+02, 6.680131188771972e+01, -1.328068155288572e+01]
    c = [-7.784894002430293e-03, -3.223964580411365e-01, -2.400758277161838e+00, -2.549732539343734e+00, 4.374664141464968e+00, 2.938163982698783e+00]
    d = [7.784695709041462e-03, 3.224671290700398e-01, 2.445134137142996e+00, 3.754408661907416e+00]
    if p < 0.02425:
        q = math.sqrt(-2 * math.log(p))
        return (((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]) / ((((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1)
    if p > 1 - 0.02425:
        q = math.sqrt(-2 * math.log(1 - p))
        return -(((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]) / ((((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1)
    q = p - 0.5
    r = q * q
    return (((((a[0] * r + a[1]) * r + a[2]) * r + a[3]) * r + a[4]) * r + a[5]) * q / (((((b[0] * r + b[1]) * r + b[2]) * r + b[3]) * r + b[4]) * r + 1)


def _pois_sf(lam: float, k: float) -> float:
    n = int(math.floor(k))
    term, cdf = math.exp(-lam), 0.0
    for i in range(n + 1):
        if i:
            term *= lam / i
        cdf += term
    return 1.0 - cdf


def poisson_mean(p_over: float, point: float) -> float:
    lo, hi = 0.01, 40.0
    for _ in range(50):
        mid = (lo + hi) / 2
        if _pois_sf(mid, point) < p_over:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def stat_sd(stat: str, mean: float) -> float:
    return math.sqrt(max(DISP[stat] * max(mean, 0.05), 1e-6))


def line_to_mean(stat: str, point: float, p_over: float | None) -> float:
    """Sportsbook point (+ de-vigged over probability when both prices exist) -> the stat's mean."""
    if p_over is not None and stat in COUNT_STATS and abs(point - round(point)) > 0.3:
        return poisson_mean(p_over, point)
    med = point
    if p_over is not None:
        med = point + stat_sd(stat, max(point, 0.5)) * z_of(p_over)
    return max(0.0, med * (1 + SKEW[stat]))


def collect_outcomes(outcomes) -> dict:
    """outcomes: iterable of (player, market, label, price, point, bookmaker) -> {norm_name: {stat: mean}}.
    Per book the Over/Under pair at the same point gives a de-vigged over probability; points are medians across books."""
    pts, ou = defaultdict(lambda: defaultdict(list)), defaultdict(dict)
    for player, market, label, price, point, book in outcomes:
        if shadow_out(book):          # sharp books: saved in props_raw.json, kept out of the means until tested
            continue
        stat = MARKET_STAT.get(market)
        if not stat or point in (None, "") or label not in ("Over", "Under"):
            continue
        n = norm_name(player)
        if label == "Over":
            pts[n][stat].append(float(point))
        if price not in (None, ""):
            ou[(n, stat, book)][label] = (float(point), float(price))
    pover = defaultdict(list)
    for (n, stat, book), d in ou.items():
        if "Over" in d and "Under" in d and d["Over"][0] == d["Under"][0]:
            po, pu = implied(d["Over"][1]), implied(d["Under"][1])
            pover[(n, stat)].append((d["Over"][0], po / (po + pu)))
    out = {}
    for n, by in pts.items():
        rec = {}
        for stat, vals in by.items():
            point = float(np.median(vals))
            pr = pover.get((n, stat))
            p_over = float(np.mean([p for _, p in pr])) if pr else None
            if pr and stat in COUNT_STATS:          # average the price-implied Poisson means per book
                rec[stat] = float(np.mean([line_to_mean(stat, pt, p) for pt, p in pr]))
            else:
                rec[stat] = line_to_mean(stat, point, p_over)
        out[n] = rec
    return out


# ------------------------------------------------------------------ sources
def dk_games(dk_rows: list[dict]) -> dict:
    """{frozenset({away, home}): (away, home, start_et)} from the DK file's Game Info column."""
    games = {}
    for r in dk_rows:
        gi = r.get("Game Info") or ""
        m = re.match(r"(\w+)@(\w+)\s+(\d\d/\d\d/\d{4})\s+(\d\d:\d\d[AP]M)", gi)
        if m:
            a, h = ABBR_ALIASES.get(m.group(1), m.group(1)), ABBR_ALIASES.get(m.group(2), m.group(2))   # DK "SAS" = Odds API "SA"
            try:
                start = dt.datetime.strptime(m.group(3) + " " + m.group(4), "%m/%d/%Y %I:%M%p").replace(tzinfo=ET)
            except ValueError:
                start = None
            games[frozenset((a, h))] = (a, h, start)
    return games


def odds_api_get(path: str, params: dict):
    q = urllib.parse.urlencode(params)
    with urllib.request.urlopen(f"{ODDS_API}/{path}?{q}", timeout=60) as r:
        if odds_credits:
            odds_credits.note(r.headers, "props-nba", path)
        return json.load(r), r.headers.get("x-requests-remaining"), r.headers.get("x-requests-used")


def from_odds_api(key: str, games: dict, markets: list[str], max_games: int = 0, log=print) -> tuple[list, dict]:
    """One /events call + one /events/<id>/odds per slate game. Returns (outcomes, info)."""
    events, remaining, _ = odds_api_get("events", {"apiKey": key})
    picked = []
    for ev in events:
        h = NAME_TO_ABBR.get(ev.get("home_team", "")); a = NAME_TO_ABBR.get(ev.get("away_team", ""))
        if h and a and frozenset((a, h)) in games:
            picked.append((ev, a, h))
    if max_games:
        picked = picked[:max_games]
    need = len(picked) * len(markets)
    log(f"  odds api: {len(picked)} of {len(events)} events match the slate; {need} credits needed, {remaining} remaining")
    if remaining is not None and int(remaining) < need:
        log(f"  not enough Odds API credits ({remaining} < {need}) - skipping the sportsbook pull")
        return [], {"events": len(picked), "credits": 0, "remaining": remaining}
    outcomes, used_total, failed, player_games = [], 0, [], {}
    for ev, a, h in picked:
        # one game's request failing (timeout, 429, 5xx) used to throw away every game already fetched: the build then ran
        # on Kalshi + the box-score fallback for the whole slate without saying so. Retry it, then go on without that game.
        data = None
        for attempt in range(len(RETRY_WAITS) + 1):
            try:
                data, remaining, used = odds_api_get(f"events/{ev['id']}/odds", {"apiKey": key, "bookmakers": PROPS_BOOKS, "markets": ",".join(markets), "oddsFormat": "american"})
                break
            except Exception as e:  # noqa: BLE001 - never the URL in the log: it carries the API key
                code = getattr(e, "code", None)
                why = f"HTTP {code}" if code else type(e).__name__
                if code in (401, 403, 422) or attempt == len(RETRY_WAITS):
                    log(f"  {a}@{h}: FAILED ({why}) - no sportsbook props for this game")
                    break
                log(f"  {a}@{h}: request failed ({why}) - trying again in {RETRY_WAITS[attempt]}s")
                time.sleep(RETRY_WAITS[attempt])
        if data is None:
            failed.append(f"{a}@{h}")
            continue
        n = 0
        for book in data.get("bookmakers", []):
            for m in book.get("markets", []):
                for o in m.get("outcomes", []):
                    outcomes.append((o.get("description", ""), m["key"], o.get("name"), o.get("price"), o.get("point"), book.get("key")))
                    player_games[norm_name(o.get("description", ""))] = [a, h]
                    n += 1
        used_total += len(markets)
        log(f"  {a}@{h}: {n} outcomes from {len(data.get('bookmakers', []))} books (remaining {remaining})")
    if failed:
        log(f"  WARNING: sportsbook props missing for {len(failed)} of {len(picked)} games: {', '.join(failed)}")
    return outcomes, {"events": len(picked), "credits": used_total, "remaining": remaining, "failed": failed, "player_games": player_games}


def from_kalshi(day: dt.date, log=print, games: dict | None = None) -> tuple[dict, dict]:
    """{norm_name: {stat: mean}} from Kalshi's NBA ladders on `day`, plus {norm_name: {"dd": p, "td": p}}.

    games = dk_games(): Kalshi lists every game of the day, and its off-slate players used to reach slate players with the
    same initial and last name (Aaron/Andrew Wiggins, 12/12-12/16). Markets whose ticker names another game are dropped;
    from_kalshi.teams then holds {norm_name: team} (props_nba spelling) read from the ticker for the guard's team check."""
    from kalshi import event_date, fetch_series, median_from_ladder, mid, poisson_fit, ticker_teams
    ladders, counts, extra = defaultdict(list), {}, defaultdict(dict)
    want = set(games) if games else None
    teams, off = defaultdict(set), 0
    for series, stat in {**KALSHI_SERIES, **KALSHI_EXTRA}.items():
        try:
            mks = fetch_series(series)
        except Exception as e:  # noqa: BLE001
            log(f"  kalshi {series}: {e}")
            continue
        n = 0
        for mk in mks:
            if event_date(mk.get("event_ticker", "")) != day:
                continue
            title = mk.get("title") or ""
            name = title.split(":")[0].strip() if ":" in title else None
            p = mid(mk)
            if not name or p is None:
                continue
            team, game = ticker_teams(mk, "NBA")
            if want is not None and game is not None and game not in want:
                off += 1
                continue
            if team:
                teams[norm_name(name)].add(team)
            if stat in ("dd", "td"):
                extra[norm_name(name)][stat] = p; n += 1
                continue
            if mk.get("floor_strike") is None:
                continue
            ladders[(norm_name(name), stat)].append((float(mk["floor_strike"]) + 0.5, p))
            n += 1
        counts[series] = n
    log("  kalshi markets on the slate: " + (", ".join(f"{k} {v}" for k, v in counts.items()) or "none")
        + (f"; {off} markets of other games that day dropped" if off else ""))
    from_kalshi.teams = {n: next(iter(t)) for n, t in teams.items() if len(t) == 1}
    out = defaultdict(dict)
    for (n, stat), pts in ladders.items():
        lad = sorted((int(round(t)), p) for t, p in pts)
        if stat in COUNT_STATS or (lad and lad[-1][0] <= 12):
            kmin = lad[0][0]
            if kmin >= 1 and (kmin == 1 or lad[0][1] >= 0.85) and lad[-1][1] <= 0.15 and all(b[0] == a[0] + 1 for a, b in zip(lad, lad[1:])):
                mean = (kmin - 1) + sum(p for _, p in lad)           # E[X] = sum_k P(X >= k)
            else:
                mean = poisson_fit(lad)
        else:
            med = median_from_ladder(pts)
            mean = med * (1 + SKEW.get(stat, 0.02)) if med is not None else None
        if mean is not None:
            out[n][stat] = round(float(mean), 3)
    return dict(out), dict(extra)


from_kalshi.teams = {}


def merge_sources(book: dict, kalshi: dict) -> dict:
    """Mean of the two sources per stat where both exist, else whichever exists."""
    out = {n: dict(v) for n, v in book.items()}
    for n, rec in kalshi.items():
        cur = out.setdefault(n, {})
        for stat, v in rec.items():
            cur[stat] = (cur[stat] + v) / 2 if stat in cur else v
    return out


# ------------------------------------------------------------------ monte carlo
def _nb_cdf_table(mean: float, disp: float, pmax: float = 0.99995) -> np.ndarray:
    """CDF of NegativeBinomial(mean, var = disp*mean) on 0..K (K where the CDF passes pmax). disp <= 1 -> Poisson."""
    mean = max(mean, 1e-3)
    K = int(mean + 12 * math.sqrt(disp * mean) + 10)
    k = np.arange(K + 1)
    if disp <= 1.0001:
        logp = -mean + k * math.log(mean) - np.array([math.lgamma(i + 1) for i in k])
    else:
        r = mean / (disp - 1.0)
        p = 1.0 / disp                                   # P(success); mean = r (1-p)/p
        logp = (np.array([math.lgamma(i + r) for i in k]) - math.lgamma(r) - np.array([math.lgamma(i + 1) for i in k])
                + r * math.log(p) + k * math.log(1 - p))
    cdf = np.cumsum(np.exp(logp))
    return np.minimum(cdf / max(cdf[-1], 1e-12) if cdf[-1] < pmax else cdf, 1.0)


def simulate_player(means: dict, n: int = 20000, rng: np.random.Generator | None = None) -> dict:
    """Correlated per-stat draws -> DK points. Returns proj, percentiles, P(DD), P(TD), per-stat means used."""
    rng = rng or np.random.default_rng(0)
    z_min = rng.standard_normal(n)
    draws = {}
    for stat in STATS:
        m = float(means.get(stat, 0.0) or 0.0)
        if m <= 0:
            draws[stat] = np.zeros(n)
            continue
        rho = RHO[stat]
        z = rho * z_min + math.sqrt(1 - rho * rho) * rng.standard_normal(n)
        u = 0.5 * (1.0 + np.vectorize(math.erf)(z / math.sqrt(2.0)))
        cdf = _nb_cdf_table(m, DISP[stat])
        draws[stat] = np.searchsorted(cdf, u, side="left").astype(np.float64)
    tens = sum((draws[s] >= 10).astype(np.int8) for s in ("pts", "reb", "ast", "stl", "blk"))
    dk = sum(DK[s] * draws[s] for s in STATS) + 1.5 * (tens >= 2) + 3.0 * (tens >= 3)
    q = np.percentile(dk, QS)
    return {"proj": float(dk.mean()), "q": {k: float(v) for k, v in zip(QS, q)},
            "p_dd": float((tens >= 2).mean()), "p_td": float((tens >= 3).mean()),
            "stats": {s: float(draws[s].mean()) for s in STATS}}


def primary_pos(pos_str: str) -> str:
    toks = [t for t in (pos_str or "").split("/") if t]
    for t in toks:
        if t in ("PG", "SG"):
            return "G"
        if t in ("SF", "PF"):
            return "F"
        if t == "C":
            return "C"
    return "F"


def complete_means(means: dict, pos_str: str) -> tuple[dict, bool]:
    """Fill missing secondary stats from position ratios to points; PRA minus known parts fills reb/ast when possible."""
    m = {k: float(v) for k, v in means.items() if k in STATS or k == "pra"}
    pts = m.get("pts")
    if pts is None:
        return {}, False
    partial = False
    if "pra" in m:
        rest = max(m["pra"] - pts, 0.0)
        if "reb" in m and "ast" not in m:
            m["ast"] = max(rest - m["reb"], 0.0); partial = True
        elif "ast" in m and "reb" not in m:
            m["reb"] = max(rest - m["ast"], 0.0); partial = True
        elif "reb" not in m and "ast" not in m:
            f = FILL[primary_pos(pos_str)]
            share = f["reb"] / (f["reb"] + f["ast"])
            m["reb"], m["ast"] = rest * share, rest * (1 - share); partial = True
    f = FILL[primary_pos(pos_str)]
    for s in STATS:
        if s not in m:
            m[s] = pts * f[s]; partial = True
    return {s: m[s] for s in STATS}, partial


def _first_names_agree(a: str, b: str) -> bool:
    """'alex' ~ 'alexandre', 'herb' ~ 'herbert', 'pj' ~ 'p j'; 'aaron' !~ 'andrew'."""
    fa, fb = norm_name(a).split()[:-1], norm_name(b).split()[:-1]
    fa, fb = "".join(fa), "".join(fb)
    return bool(fa and fb) and (fa.startswith(fb) or fb.startswith(fa))


def match_players(dk_rows: list[dict], means: dict) -> dict:
    """{dk row index: means} by norm_name, then by first-initial + last-name when unique AND the first names agree.

    The loose pass used to hand a DK player the props of a different player with the same initial and last name who was
    not in the DK file (Kalshi lists every game of the day): Aaron Wiggins' line went to Andrew Wiggins, Keyonte George's
    to Kyshawn George, Ausar Thompson's to Amen Thompson, and it could overwrite the player's own exact match (12/12-12/16).
    An exact match now always wins, and the loose pass needs one first name to be a prefix of the other."""
    by_norm = {norm_name(r.get("Name") or ""): i for i, r in enumerate(dk_rows)}
    by_key = defaultdict(list)
    for i, r in enumerate(dk_rows):
        by_key[name_key(r.get("Name") or "")].append(i)
    out, loose = {}, defaultdict(list)
    for n, rec in means.items():
        i = by_norm.get(n)
        if i is not None:
            out[i] = rec
            continue
        ks = {norm_name(dk_rows[k].get("Name") or ""): k for k in by_key.get(name_key(n), [])}   # Showdown lists a player twice
        if len(ks) == 1:
            dk_name, k = next(iter(ks.items()))
            if _first_names_agree(n, dk_name):
                loose[k].append(rec)
    for k, recs in loose.items():
        if k not in out and len(recs) == 1:
            out[k] = recs[0]
    return out


def build_rows(dk_rows: list[dict], means: dict, sims: int = 20000, seed: int = 0, fallback: dict | None = None,
               keep_no_props: set | None = None, minutes: dict | None = None) -> tuple[list[list], dict]:
    rng = np.random.default_rng(seed)
    matched = match_players(dk_rows, means)
    rows, n_full, n_partial, n_fb, dropped = [], 0, 0, 0, []
    # A player priced NO_PROPS_OUT_SALARY or more with no points line, on a team whose props are posted, is almost always
    # out: on the first graded live slates (12/8-12/15) 7 of 8 such players did not play while the fallback gave them
    # about 18 DK. They get no projection. A team with no props at all (books not up yet) keeps its fallback rows.
    # Salary = the player's lowest row, so a Showdown captain row (1.5x) does not trip the rule.
    # Same for a cheaper player whose recent minutes (ESPN box, `minutes`) are NO_PROPS_OUT_MINUTES or more: books post a
    # line for every healthy regular, so a missing one means he is out or in doubt. Live 12/12-12/17: 14 of 15 such
    # players did not play (Hachimura, Jones Jr., Gordon 12/17: proj 22-29, Hachimura in 7 of the 20 lineups).
    propped_teams = {dk_rows[i].get("TeamAbbrev") or "" for i, rec in matched.items() if rec.get("pts")}
    low_sal: dict = {}
    for r in dk_rows:
        try:
            v = float(r.get("Salary") or 0)
        except ValueError:
            continue
        k = norm_name(r.get("Name") or "")
        low_sal[k] = min(low_sal.get(k, v), v)
    for i, r in enumerate(dk_rows):
        name = r.get("Name") or ""
        raw_team = r.get("TeamAbbrev") or ""
        team = ABBR_ALIASES.get(raw_team, raw_team)
        gi = r.get("Game Info") or ""
        mg = re.match(r"(\w+)@(\w+)", gi)
        # compare DK's own abbreviation with DK's Game Info (both raw), then alias the result like `team`. Comparing the
        # aliased team ("SA") with the raw away side ("SAS") made every aliased AWAY team its own opponent (12/12-12/16).
        opp = (mg.group(2) if raw_team == mg.group(1) else mg.group(1)) if mg else ""
        opp = ABBR_ALIASES.get(opp, opp)
        pos_str = r.get("Roster Position") or r.get("Position") or ""
        rec = matched.get(i)
        if rec and rec.get("pts"):
            m, partial = complete_means(rec, pos_str)
            s = simulate_player(m, sims, rng)
            n_partial += partial; n_full += not partial
            rows.append([name, team, opp, pos_str, r.get("Salary") or "", round(s["proj"], 2)] + [round(s["q"][k], 2) for k in QS]
                        + [round(s["p_dd"], 3), round(s["p_td"], 3)] + [round(m[x], 2) for x in STATS]
                        + [len([k for k in rec if k in STATS or k == "pra"]), "props_partial" if partial else "props_nba"])
        elif fallback and norm_name(name) in fallback:
            # keep_no_props: confirmed/expected starters at the near-lock pull (a star cleared late, before books post his
            # line: Wembanyama 12/13, no line, played, 90 DK) keep the fallback instead of being treated as out
            try:
                recent_min = float((minutes or {}).get(norm_name(name)) or 0)
            except (TypeError, ValueError):
                recent_min = 0.0
            if (raw_team in propped_teams
                    and (low_sal.get(norm_name(name), 0) >= NO_PROPS_OUT_SALARY or recent_min >= NO_PROPS_OUT_MINUTES)
                    and norm_name(name) not in (keep_no_props or set())):
                if name not in dropped:
                    dropped.append(name)
                continue
            n_fb += 1
            rows.append([name, team, opp, pos_str, r.get("Salary") or "", round(float(fallback[norm_name(name)]), 2)] + [""] * 6
                        + ["", ""] + [""] * 7 + [0, "fallback"])
    rows.sort(key=lambda x: -float(x[5]))
    return rows, {"players": len(rows), "full": n_full, "partial": n_partial, "fallback": n_fb, "dk_rows": len(dk_rows),
                  "unmatched_props": len(means) - len(matched), "no_props_dropped": dropped}


def write_csv(path: str, rows: list[list]):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(HEADER)
        w.writerows(rows)


def load_props_json(path: str) -> list:
    """Offline source: {"outcomes": [[player, market, label, price, point, book], ...]} or a saved /odds payload list."""
    d = json.load(open(path, encoding="utf-8"))
    if isinstance(d, dict) and "outcomes" in d:
        return [tuple(o) for o in d["outcomes"]]
    out = []
    for ev in (d if isinstance(d, list) else [d]):
        for book in ev.get("bookmakers", []):
            for m in book.get("markets", []):
                for o in m.get("outcomes", []):
                    out.append((o.get("description", ""), m["key"], o.get("name"), o.get("price"), o.get("point"), book.get("key")))
    return out


def run(dk_path: str, out_path: str, date: str | None = None, props_json: str | None = None, use_odds_api: bool = True,
        use_kalshi: bool = True, markets: list[str] | None = None, max_games: int = 0, sims: int = 20000, seed: int = 0,
        fallback_proj: str | None = None, auto_fallback: bool = True, log=print, keep_no_props: set | None = None,
        allow_guard: bool = False, replay: str | None = None) -> dict:
    """replay = a props_raw.json saved by an earlier run: rebuild those exact projections with no live pulls (same props,
    Kalshi teams, fallback numbers, minutes, last-10 averages and keep_no_props; same seed and sims as saved unless given).
    A guard block raises proj_guard.GuardBlocked (a RuntimeError, so callers' `except Exception` keep running); the CLI
    turns it into exit code 4."""
    dk_rows = list(csv.DictReader(open(dk_path, encoding="utf-8-sig")))
    games = dk_games(dk_rows)
    starts = [s for _, _, s in games.values() if s]
    day = dt.date.fromisoformat(date) if date else (min(starts).date() if starts else dt.datetime.now(ET).date())
    markets = markets or MARKETS
    info = {"date": day.isoformat(), "games": len(games), "sources": []}
    book_means, kal_means, kal_extra, kal_teams, book_games = {}, {}, {}, {}, {}
    raw: dict = {}
    saved = json.load(open(replay, encoding="utf-8")) if replay else None
    if saved:
        book_means, kal_means = saved.get("book_means") or {}, saved.get("kalshi_means") or {}
        kal_teams, book_games = saved.get("kalshi_teams") or {}, saved.get("book_games") or {}
        if keep_no_props is None and saved.get("keep_no_props"):
            keep_no_props = set(saved["keep_no_props"])
        seed = saved.get("seed", seed) if seed in (None, 0) else seed
        sims = saved.get("sims", sims)
        info["sources"].append(f"replay {Path(replay).name} (saved {saved.get('saved_at', '?')})")
        if not saved.get("kalshi_teams") and kal_means:
            log("  replay: this file predates the Kalshi slate filter, so off-slate Kalshi players are still in it")
    elif props_json:
        book_means = collect_outcomes(load_props_json(props_json))
        info["sources"].append(f"file {Path(props_json).name} ({len(book_means)} players)")
    else:
        key = os.environ.get("ODDS_API_KEY")
        if use_odds_api and key:
            try:
                outcomes, oi = from_odds_api(key, games, markets, max_games, log)
                book_games = oi.pop("player_games", {})
                book_means = collect_outcomes(outcomes)
                raw["odds_api_outcomes"] = outcomes
                info["sources"].append(f"odds api {oi['events']} games / {oi['credits']} credits ({len(book_means)} players)")
                info["odds_api"] = oi
            except Exception as e:  # noqa: BLE001
                log(f"  odds api failed: {type(e).__name__}{' HTTP ' + str(e.code) if getattr(e, 'code', None) else ''}")
            if not book_means:
                log("  WARNING: NO sportsbook props for this slate - projections are Kalshi + the box-score fallback only (weakest setup)")
                info["warning"] = "no sportsbook props"
        elif use_odds_api:
            log("  ODDS_API_KEY not set - sportsbook props skipped")
        if use_kalshi:
            try:
                from_kalshi.teams = {}
                kal_means, kal_extra = from_kalshi(day, log, games=games)
                kal_teams = dict(getattr(from_kalshi, "teams", {}) or {})
                info["sources"].append(f"kalshi ({len(kal_means)} players)")
            except Exception as e:  # noqa: BLE001
                log(f"  kalshi failed: {e}")
    means = merge_sources(book_means, kal_means)
    fallback = None
    if saved:
        fallback = {k: float(v) for k, v in (saved.get("fallback") or {}).items()} or None
    elif fallback_proj and os.path.exists(fallback_proj):
        fallback = {norm_name(r.get("name") or r.get("Name") or ""): float(r.get("proj") or 0) for r in csv.DictReader(open(fallback_proj, encoding="utf-8-sig"))}
        fallback = {k: v for k, v in fallback.items() if v > 0}
    elif not props_json and auto_fallback:
        # players with no points prop: their last-10 DK average from ESPN box scores (only if they played in their
        # team's last game), the way NFL keeps its existing projection for players without props
        from sports.nba_minutes import fallback_dk
        sal = {}
        for r in dk_rows:
            if (r.get("Status") or "").strip().upper() in ("O", "OUT", "INJ", "SUSP", "D"):
                continue                     # DK lists him out (or doubtful): no fallback projection
            try:
                sal[norm_name(r.get("Name") or "")] = float(r.get("Salary") or 0)
            except ValueError:
                pass
        fallback = {k: v for k, v in fallback_dk(day, sal, log=log).items() if v > 0}
        info["fallback_source"] = f"espn box-score fallback model ({len(fallback)} players available)"
    # recent ESPN minutes per player (blank if unavailable): input for sports.nba_redistribute on late Outs, and for the
    # no-props-regular rule in build_rows
    if saved:
        mins = saved.get("minutes") or {}
    else:
        try:
            from sports.nba_minutes import recent_minutes
            mins = recent_minutes(day, log=log) if not props_json else {}
        except Exception as e:  # noqa: BLE001
            log(f"  recent minutes unavailable ({e})")
            mins = {}
    rows, stats = build_rows(dk_rows, means, sims, seed, fallback, keep_no_props, mins)

    # ---- guard: every props line must belong to exactly one DK player on the right team (sports/proj_guard.py)
    from sports import proj_guard
    if saved:
        l10 = saved.get("last10") or {}
    elif props_json:
        l10 = {}
    else:
        try:
            from sports.nba_minutes import recent_dk
            l10 = recent_dk(day, log=log)
        except Exception as e:  # noqa: BLE001
            log(f"  last-10 averages unavailable for the guard ({e})")
            l10 = {}
    rep = proj_guard.check_props(dk_rows, proj_guard.rows_to_dicts(HEADER, rows), means, book_means, kal_means, kal_teams, book_games, l10)
    quarantined = sorted(rep.quarantine_keys)
    if quarantined:
        means = {k: v for k, v in means.items() if k not in rep.quarantine_keys}
        rows, stats = build_rows(dk_rows, means, sims, seed, fallback, keep_no_props, mins)
        again = proj_guard.check_props(dk_rows, proj_guard.rows_to_dicts(HEADER, rows), means, book_means, kal_means, kal_teams, book_games, l10)
        again.quarantine = rep.quarantine + again.quarantine
        again.block = [b for b in rep.block if b["code"] == "join_broken"] + again.block
        rep = again

    for r in rows:
        r.append(mins.get(norm_name(r[0]), ""))
    stats["with_minutes"] = sum(1 for r in rows if r[-1] != "")
    info.update(stats)
    dropped = set(stats.get("no_props_dropped") or [])
    if dropped:      # treated as out on purpose ($6K+ or a 26+ minute regular with no props): not a missed projection
        keep = [f for f in rep.flags if not (f["code"] == "unprojected" and f["msg"].split(" ($")[0] in dropped)]
        rep.info += [dict(f, code="no_props_out") for f in rep.flags if f not in keep]
        rep.flags = keep
    info["guard"] = {"blocked": rep.blocked, "block": len(rep.block), "quarantined": len(rep.quarantine), "flags": len(rep.flags)}
    rep.write(Path(out_path).parent, "guard")
    rep.print(log)

    # everything this run used, so it can be replayed exactly (run(..., replay=<this file>))
    raw.update(date=day.isoformat(), saved_at=dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), dk_file=Path(dk_path).name,
               seed=seed, sims=sims, kalshi_means=kal_means, kalshi_teams=kal_teams, book_means=book_means, book_games=book_games,
               merged_means=means, quarantined=quarantined, keep_no_props=sorted(keep_no_props or []), fallback=fallback or {}, minutes=mins, last10=l10)
    if not saved:
        json.dump(raw, open(Path(out_path).with_name("props_raw.json"), "w"), default=str)
    if rep.blocked and not allow_guard:
        bad = Path(out_path).with_name(Path(out_path).stem + "_BLOCKED.csv")
        write_csv(str(bad), rows)
        log(f"  projections NOT written to {out_path}: the guard blocked them (see guard.md). They are in {bad.name}. "
            f"Fix the input, or rerun with --allow-guard after reading the report.")
        raise proj_guard.GuardBlocked("; ".join(b["msg"] for b in rep.block[:3]))
    write_csv(out_path, rows)
    if stats.get("no_props_dropped"):
        log(f"  no props at ${NO_PROPS_OUT_SALARY:,}+ or {NO_PROPS_OUT_MINUTES}+ recent minutes (treated as out, not projected): "
            f"{', '.join(stats['no_props_dropped'])}")
    log(f"  {stats['players']} projected players ({stats['full']} full props, {stats['partial']} partial, {stats['fallback']} fallback) "
        f"of {stats['dk_rows']} DK rows; {stats['unmatched_props']} prop names unmatched -> {out_path}")
    if kal_extra:
        chk = [(r[0], r[12], kal_extra[norm_name(r[0])]["dd"]) for r in rows if norm_name(r[0]) in kal_extra and "dd" in kal_extra[norm_name(r[0])] and r[12] != ""]
        if chk:
            diff = float(np.mean([abs(a - b) for _, a, b in chk]))
            log(f"  double-double check vs Kalshi KXNBA2D: {len(chk)} players, mean |P(sim) - P(kalshi)| = {diff:.3f}")
            info["dd_check"] = {"n": len(chk), "mean_abs_diff": round(diff, 3)}
    return info


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--dk", required=True, help="DraftKings salary CSV (fetch_dk_salaries.py --sport NBA)")
    ap.add_argument("--out", required=True, help="projections CSV for build_lineups_sport.py --proj")
    ap.add_argument("--date", help="slate date (ET); default: from the DK file's Game Info")
    ap.add_argument("--props-json", help="offline outcomes JSON instead of the live APIs")
    ap.add_argument("--no-odds-api", action="store_true")
    ap.add_argument("--no-kalshi", action="store_true")
    ap.add_argument("--markets", default=",".join(MARKETS), help="Odds API markets (comma list) - fewer = fewer credits")
    ap.add_argument("--max-games", type=int, default=0, help="cap the Odds API per-game calls (credits)")
    ap.add_argument("--sims", type=int, default=20000)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--fallback-proj", help="CSV (name, proj) for players without props; shapes.json gives their curve")
    ap.add_argument("--info-json", help="write the run summary here")
    ap.add_argument("--allow-guard", action="store_true", help="write the projections even if the guard blocks them (read guard.md first)")
    ap.add_argument("--replay", help="props_raw.json of an earlier run: rebuild its exact projections offline")
    a = ap.parse_args(argv)
    from sports.proj_guard import GuardBlocked
    try:
        info = run(a.dk, a.out, a.date, a.props_json, not a.no_odds_api, not a.no_kalshi, [m for m in a.markets.split(",") if m],
                   a.max_games, a.sims, a.seed, a.fallback_proj, allow_guard=a.allow_guard, replay=a.replay)
    except GuardBlocked as e:
        print(f"projection guard blocked the build: {e}", file=sys.stderr)
        sys.exit(4)
    if a.info_json:
        Path(a.info_json).parent.mkdir(parents=True, exist_ok=True)
        json.dump(info, open(a.info_json, "w"), indent=1)
    if info["players"] == 0:
        print("no projected players (no props found for this slate)", file=sys.stderr)
        sys.exit(3)


if __name__ == "__main__":
    main()
