"""NBA game lines (spread, total, moneyline) for a slate: live for nba_daily, and history for backtests.

    python jobs/sports/nba_lines.py --date 2026-12-08 --out data/sports/nba/2026-12-08/lines.csv     # live (Odds API, ESPN fallback)
    python jobs/sports/nba_lines.py --history 2026-10-20 2026-12-07 --out lines_nba_2026-27.csv       # closing lines (ESPN)

LIVE   The Odds API /odds with markets h2h,spreads,totals (ONE call for every game = 3 credits): the median main line
       across US books. Without a key, or if it fails, ESPN's public scoreboard (free) gives one book's line.
HISTORY  ESPN's core odds feed, "close" block (last price before tip) of the first book listed - the same source
       as the 2024-25 / 2025-26 files in E:\\My Backups\\SaberSim_Archive\\grok_extras (lines_nba_<season>.csv).

Output columns (one row per game, home perspective): date, away_team, home_team, home_spread, total, home_ml, away_ml,
source. Team codes are canonical DK codes (see canon()). team_view() turns rows into per-team (spread, total,
implied team total, win prob) for the sim.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import os
import statistics
import sys
import time
import urllib.parse
import urllib.request

try:
    sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    import odds_credits   # Q674 credit ledger (info only)
except ImportError:
    odds_credits = None

UA = {"User-Agent": "Mozilla/5.0 (gridiron-sim)"}
ODDS_API = "https://api.the-odds-api.com/v4/sports/basketball_nba/odds"
ESPN_SB = "https://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard"
ESPN_CORE = "https://sports.core.api.espn.com/v2/sports/basketball/leagues/nba/events/{eid}/competitions/{eid}/odds"

# every alias seen across DK (old + new), SaberSim, ESPN and the Odds API -> one canonical code
_ALIAS = {"GS": "GSW", "GSW": "GSW", "NY": "NYK", "NYK": "NYK", "NO": "NOP", "NOP": "NOP", "SA": "SAS", "SAS": "SAS",
          "PHO": "PHX", "PHX": "PHX", "UTAH": "UTA", "UTA": "UTA", "WSH": "WAS", "WAS": "WAS", "BRK": "BKN", "BKN": "BKN",
          "CHO": "CHA", "CHA": "CHA"}
NAME = {"Atlanta Hawks": "ATL", "Boston Celtics": "BOS", "Brooklyn Nets": "BKN", "Charlotte Hornets": "CHA", "Chicago Bulls": "CHI",
        "Cleveland Cavaliers": "CLE", "Dallas Mavericks": "DAL", "Denver Nuggets": "DEN", "Detroit Pistons": "DET",
        "Golden State Warriors": "GSW", "Houston Rockets": "HOU", "Indiana Pacers": "IND", "Los Angeles Clippers": "LAC",
        "LA Clippers": "LAC", "Los Angeles Lakers": "LAL", "Memphis Grizzlies": "MEM", "Miami Heat": "MIA", "Milwaukee Bucks": "MIL",
        "Minnesota Timberwolves": "MIN", "New Orleans Pelicans": "NOP", "New York Knicks": "NYK", "Oklahoma City Thunder": "OKC",
        "Orlando Magic": "ORL", "Philadelphia 76ers": "PHI", "Phoenix Suns": "PHX", "Portland Trail Blazers": "POR",
        "Sacramento Kings": "SAC", "San Antonio Spurs": "SAS", "Toronto Raptors": "TOR", "Utah Jazz": "UTA", "Washington Wizards": "WAS"}
FIELDS = ["date", "away_team", "home_team", "home_spread", "total", "home_ml", "away_ml", "source"]


def canon(t: str) -> str:
    t = (t or "").strip().upper()
    return _ALIAS.get(t, t)


def _get(url: str, params: dict | None = None, tries: int = 3):
    if params:
        url += "?" + urllib.parse.urlencode(params)
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
                if odds_credits and "the-odds-api.com" in url:
                    odds_credits.note(r.headers, "nba-lines", "odds")
                return json.load(r)
        except Exception:  # noqa: BLE001
            if k == tries - 1:
                raise
            time.sleep(1.5 * (k + 1))


def ml_to_prob(ml) -> float | None:
    try:
        ml = float(ml)
    except (TypeError, ValueError):
        return None
    return 100 / (ml + 100) if ml > 0 else -ml / (-ml + 100)


def from_odds_api(key: str, date: str) -> list[dict]:
    data = _get(ODDS_API, {"apiKey": key, "regions": "us", "markets": "h2h,spreads,totals", "oddsFormat": "american"})
    out = []
    for ev in data:
        h, a = NAME.get(ev.get("home_team")), NAME.get(ev.get("away_team"))
        if not h or not a:
            continue
        start = dt.datetime.fromisoformat(ev["commence_time"].replace("Z", "+00:00")) - dt.timedelta(hours=5)
        if start.date().isoformat() != date:       # ET-ish date (DST error of an hour never crosses a tip date)
            continue
        sp, tot, hml, aml = [], [], [], []
        for b in ev.get("bookmakers", []):
            for m in b.get("markets", []):
                for o in m.get("outcomes", []):
                    if m["key"] == "spreads" and o.get("name") == ev["home_team"]:
                        sp.append(o.get("point"))
                    elif m["key"] == "totals" and o.get("name") == "Over":
                        tot.append(o.get("point"))
                    elif m["key"] == "h2h":
                        (hml if o.get("name") == ev["home_team"] else aml).append(o.get("price"))
        med = lambda v: statistics.median([x for x in v if x is not None]) if any(x is not None for x in v) else ""
        out.append({"date": date, "away_team": a, "home_team": h, "home_spread": med(sp), "total": med(tot),
                    "home_ml": med(hml), "away_ml": med(aml), "source": f"odds_api_median_{len(ev.get('bookmakers', []))}books"})
    return out


def _espn_events(date: str) -> list[dict]:
    data = _get(ESPN_SB, {"dates": date.replace("-", ""), "limit": 50})
    return data.get("events", [])


def _teams(ev) -> tuple[str, str]:
    comp = ev["competitions"][0]
    h = next(c for c in comp["competitors"] if c["homeAway"] == "home")
    a = next(c for c in comp["competitors"] if c["homeAway"] == "away")
    return canon(a["team"]["abbreviation"]), canon(h["team"]["abbreviation"])


def from_espn_scoreboard(date: str) -> list[dict]:
    out = []
    for ev in _espn_events(date):
        a, h = _teams(ev)
        odds = (ev["competitions"][0].get("odds") or [{}])[0]
        hs = odds.get("spread")
        if hs is None and odds.get("details"):            # "BOS -5.5": favourite lays the points
            fav, _, pts = odds["details"].rpartition(" ")
            try:
                hs = float(pts) if canon(fav) == h else -float(pts)
            except ValueError:
                hs = None
        out.append({"date": date, "away_team": a, "home_team": h, "home_spread": hs if hs is not None else "",
                    "total": odds.get("overUnder", ""), "home_ml": (odds.get("homeTeamOdds") or {}).get("moneyLine", ""),
                    "away_ml": (odds.get("awayTeamOdds") or {}).get("moneyLine", ""), "source": "espn_scoreboard"})
    return out


def _num(x):
    try:
        return float(str(x).replace("+", "")) if x not in (None, "", "OFF", "EVEN") else (100.0 if x == "EVEN" else None)
    except ValueError:
        return None


def from_espn_close(date: str) -> list[dict]:
    """Closing lines from ESPN's core odds feed (history)."""
    out = []
    for ev in _espn_events(date):
        a, h = _teams(ev)
        row = {"date": date, "away_team": a, "home_team": h, "home_spread": "", "total": "", "home_ml": "", "away_ml": "", "source": ""}
        try:
            items = _get(ESPN_CORE.format(eid=ev["id"])).get("items", [])
        except Exception:  # noqa: BLE001
            items = []
        for it in items:
            hc = ((it.get("homeTeamOdds") or {}).get("close") or {})
            ac = ((it.get("awayTeamOdds") or {}).get("close") or {})
            tc = (it.get("close") or {})
            hs = _num((hc.get("pointSpread") or {}).get("american"))
            tot = _num((tc.get("total") or {}).get("american"))
            if tot is not None:
                tot = abs(tot)
            if hs is None and it.get("spread") is not None:
                hs = _num(it.get("spread"))
            if tot is None:
                tot = _num(it.get("overUnder"))
            hml = _num((hc.get("moneyLine") or {}).get("american"))
            aml = _num((ac.get("moneyLine") or {}).get("american"))
            if hs is not None and hml is not None and aml is not None and hml != aml:
                # ESPN sometimes swaps sides inside the spread block: the moneyline favourite lays the points
                if (hml < aml and hs > 0) or (hml > aml and hs < 0):
                    hs = -hs
            if hs is not None or tot is not None:
                row.update(home_spread=hs if hs is not None else "", total=tot if tot is not None else "",
                           home_ml=hml if hml is not None else "", away_ml=aml if aml is not None else "",
                           source=f"espn_close_{(it.get('provider') or {}).get('name', '?')}")
                break
        if not row["source"]:                     # fall back to the scoreboard's line
            sb = next((r for r in from_espn_scoreboard(date) if r["home_team"] == h), None)
            if sb:
                row.update({k: sb[k] for k in ("home_spread", "total", "home_ml", "away_ml", "source")})
        out.append(row)
    return out


def live(date: str, log=print) -> list[dict]:
    key = os.environ.get("ODDS_API_KEY")
    if key:
        try:
            rows = from_odds_api(key, date)
            if rows:
                log(f"  lines: {len(rows)} games from the Odds API")
                return rows
        except Exception as e:  # noqa: BLE001
            log(f"  lines: Odds API failed ({e}); trying ESPN")
    try:
        rows = from_espn_scoreboard(date)
        log(f"  lines: {len(rows)} games from ESPN")
        return rows
    except Exception as e:  # noqa: BLE001
        log(f"  lines: ESPN failed ({e}) - no game lines; the sim runs without game context")
        return []


def read_csv(path: str) -> list[dict]:
    """Our own CSV or a grok_extras lines_nba_<season>.csv (same leading column names)."""
    return list(csv.DictReader(open(path, encoding="utf-8")))


def team_view(rows: list[dict]) -> dict:
    """{team: {opp, home, spread (team perspective, negative = favourite), total, team_total, win_p}}."""
    out = {}
    for r in rows:
        hs, tot = _num(r.get("home_spread")), _num(r.get("total"))
        h, a = canon(r["home_team"]), canon(r["away_team"])
        ph, pa = ml_to_prob(r.get("home_ml")), ml_to_prob(r.get("away_ml"))
        wp = ph / (ph + pa) if ph and pa else None
        for t, o, side in ((h, a, 1), (a, h, -1)):
            sp = hs * side if hs is not None else None
            tt = (tot / 2 - sp / 2) if (tot is not None and sp is not None) else None
            out[t] = {"opp": o, "home": side == 1, "spread": sp, "total": tot, "team_total": tt,
                      "win_p": (wp if side == 1 else 1 - wp) if wp is not None else None}
    return out


def write_csv(path: str, rows: list[dict]):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--date")
    ap.add_argument("--history", nargs=2, metavar=("START", "END"))
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    if a.history:
        d0, d1 = (dt.date.fromisoformat(x) for x in a.history)
        rows = []
        while d0 <= d1:
            try:
                got = from_espn_close(d0.isoformat())
            except Exception as e:  # noqa: BLE001
                print(f"{d0}: failed {e}", file=sys.stderr)
                got = []
            rows += got
            print(f"{d0}: {len(got)} games", flush=True)
            d0 += dt.timedelta(days=1)
    else:
        rows = live(a.date or dt.date.today().isoformat())
    write_csv(a.out, rows)
    print(f"wrote {len(rows)} rows -> {a.out}")
    if a.history:                       # also dump to the log (artifacts can't be read from the cloud)
        print("----CSV----")
        print(open(a.out).read())
    return 0


if __name__ == "__main__":
    sys.exit(main())
