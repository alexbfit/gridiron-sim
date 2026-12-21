"""
Parlay of the week: four DraftKings legs picked by the backtested rule, published for the website's Parlay page,
then graded once the games are final.

  python jobs/parlay.py pick  [--out web/data/parlay.json] [--force] [--dry-run]
  python jobs/parlay.py grade [--out web/data/parlay.json] [--history web/data/parlay_history.json]

The rule (research/parlay/backtest.py; legs held out 2018-2026 for spreads, 2025-26 for props):
  1. Every road divisional underdog against the spread, at the DraftKings line.
  2. Then DraftKings unders priced -135 to +100, one leg per game and never a game already used:
     QB passing attempts first, then RB rushing attempts, cheapest juice first inside each tier.
Stops at 4 legs. Only games that haven't kicked off count, so the Sunday-morning run covers Sunday + Monday.

Cost: one Odds API call for DraftKings spreads (1 credit) plus one event call per remaining game for the two
attempt markets (2 credits each), about 25 credits a week. pick runs once per week unless --force.
grade reads nflverse (scores + weekly player stats) and costs nothing.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import gzip
import io
import json
import os
import urllib.parse
import urllib.request
from pathlib import Path

try:
    import odds_credits   # credit ledger (info only)
except ImportError:          # pragma: no cover
    odds_credits = None

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "web" / "data" / "parlay.json"
HISTORY = ROOT / "web" / "data" / "parlay_history.json"
API = "https://api.the-odds-api.com/v4/sports/americanfootball_nfl"
GAMES_CSV = "https://raw.githubusercontent.com/nflverse/nfldata/master/data/games.csv"
STATS_CSV = "https://github.com/nflverse/nflverse-data/releases/download/stats_player/stats_player_week_{season}.csv.gz"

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
DIVISIONS = [
    {"BUF", "MIA", "NE", "NYJ"}, {"BAL", "CIN", "CLE", "PIT"}, {"HOU", "IND", "JAX", "TEN"}, {"DEN", "KC", "LV", "LAC"},
    {"DAL", "NYG", "PHI", "WAS"}, {"CHI", "DET", "GB", "MIN"}, {"ATL", "CAR", "NO", "TB"}, {"ARI", "LA", "SF", "SEA"},
]
TEAM_FIX = {"LAR": "LA", "JAC": "JAX", "WSH": "WAS", "OAK": "LV", "STL": "LA", "SD": "LAC"}
MIN_PRICE, MAX_PRICE = -135, 100
PROP_MARKETS = {"player_pass_attempts": "pass attempts", "player_rush_attempts": "rush attempts"}
STAT_COL = {"player_pass_attempts": "attempts", "player_rush_attempts": "carries"}
MAX_LEGS = 4


def team(t: str | None) -> str | None:
    t = NAME_TO_ABBR.get(t, t)
    return TEAM_FIX.get(t, t)


def same_division(a: str, b: str) -> bool:
    return any(a in d and b in d for d in DIVISIONS)


def decimal(price: float) -> float:
    return 1 + price / 100 if price > 0 else 1 + 100 / -price


def american(dec: float) -> int:
    return round((dec - 1) * 100) if dec >= 2 else round(-100 / (dec - 1))


def norm(name: str) -> str:
    s = "".join(c for c in (name or "").lower() if c.isalnum() or c == " ")
    for suf in (" jr", " sr", " ii", " iii", " iv", " v"):
        if s.endswith(suf):
            s = s[: -len(suf)]
    return s.replace(" ", "")


def api_get(path: str, params: dict) -> list | dict:
    q = urllib.parse.urlencode({**params, "apiKey": os.environ["ODDS_API_KEY"], "oddsFormat": "american"})
    with urllib.request.urlopen(f"{API}{path}?{q}", timeout=60) as r:
        if odds_credits:
            odds_credits.note(r.headers, "parlay", path.split("/")[-1])
        return json.load(r)


# ------------------------------------------------------------------ picking (pure: easy to test)

def spread_legs(events: list[dict], now: dt.datetime) -> list[dict]:
    """Road divisional underdogs at the DraftKings spread, earliest kickoff first."""
    out = []
    for ev in sorted(events, key=lambda e: e["commence_time"]):
        if dt.datetime.fromisoformat(ev["commence_time"].replace("Z", "+00:00")) <= now:
            continue
        home, away = team(ev["home_team"]), team(ev["away_team"])
        if not same_division(home, away):
            continue
        for bk in ev.get("bookmakers", []):
            for m in bk.get("markets", []):
                if m["key"] != "spreads":
                    continue
                for o in m["outcomes"]:
                    if team(o["name"]) == away and o.get("point") is not None and float(o["point"]) > 0:
                        out.append({"kind": "spread", "event_id": ev["id"], "game": f"{away}@{home}", "kickoff": ev["commence_time"],
                                    "team": away, "line": float(o["point"]), "price": int(o["price"]),
                                    "pick": f"{away} +{float(o['point']):g}", "detail": f"at {home}, spread"})
    return out


def prop_legs(event: dict) -> list[dict]:
    """Under candidates in one game: QB pass attempts (tier 2), then RB rush attempts (tier 1).
    A player with a pass-attempts line is a QB; rush-attempt lines for anyone else are treated as RBs."""
    home, away = team(event["home_team"]), team(event["away_team"])
    lines: dict[tuple[str, str], dict] = {}
    for bk in event.get("bookmakers", []):
        for m in bk.get("markets", []):
            for o in m["outcomes"]:
                if o.get("name") != "Under" or o.get("point") is None:
                    continue
                lines[(m["key"], o["description"])] = {"point": float(o["point"]), "price": int(o["price"])}
    qbs = {p for (mk, p) in lines if mk == "player_pass_attempts"}
    out = []
    for (mk, player), v in lines.items():
        if not (MIN_PRICE <= v["price"] <= MAX_PRICE):
            continue
        if mk == "player_pass_attempts":
            tier = 2
        elif mk == "player_rush_attempts" and player not in qbs:
            tier = 1
        else:
            continue
        out.append({"kind": "prop", "event_id": event["id"], "game": f"{away}@{home}", "kickoff": event["commence_time"],
                    "player": player, "market": mk, "line": v["point"], "price": v["price"], "tier": tier,
                    "pick": f"{player} under {v['point']:g}", "detail": PROP_MARKETS[mk]})
    return out


def choose(spreads: list[dict], props: list[dict], k: int = MAX_LEGS) -> list[dict]:
    legs, used = [], set()
    for leg in spreads:
        if leg["game"] in used:
            continue
        legs.append(leg)
        used.add(leg["game"])
        if len(legs) == k:
            return legs
    for leg in sorted(props, key=lambda p: (-p["tier"], -decimal(p["price"]), p["kickoff"])):
        if leg["game"] in used:
            continue
        legs.append({x: y for x, y in leg.items() if x != "tier"})
        used.add(leg["game"])
        if len(legs) == k:
            break
    return legs


def price_parlay(legs: list[dict]) -> dict:
    live = [l for l in legs if l.get("result") not in ("push", "void")]
    dec = 1.0
    for l in live:
        dec *= decimal(l["price"])
    return {"decimal": round(dec, 3), "american": american(dec) if live else 0, "to_win_per_10": round(10 * (dec - 1), 2)}


# ------------------------------------------------------------------ nflverse

def _csv(url: str, gz: bool = False) -> list[dict]:
    with urllib.request.urlopen(url, timeout=120) as r:
        raw = r.read()
    text = gzip.decompress(raw).decode() if gz else raw.decode()
    return list(csv.DictReader(io.StringIO(text)))


def season_week(games: list[dict], legs: list[dict]) -> tuple[int | None, int | None]:
    for l in legs:
        away, home = l["game"].split("@")
        day = l["kickoff"][:10]
        for g in games:
            if team(g["home_team"]) == home and team(g["away_team"]) == away and abs(
                    (dt.date.fromisoformat(g["gameday"]) - dt.date.fromisoformat(day)).days) <= 1:
                return int(g["season"]), int(g["week"])
    return None, None


def grade_legs(entry: dict, games: list[dict], stats_rows: list[dict] | None) -> bool:
    """Fill each leg's result (win/loss/push/void) when it can be settled. Returns True if anything changed."""
    changed = False
    season, week = entry.get("season"), entry.get("week")
    for leg in entry["legs"]:
        if leg.get("result"):
            continue
        away, home = leg["game"].split("@")
        g = next((g for g in games if int(g["season"]) == season and int(g["week"]) == week
                  and team(g["home_team"]) == home and team(g["away_team"]) == away), None)
        if not g or g.get("result") in ("", None):
            continue                                    # not final yet
        if leg["kind"] == "spread":
            margin = float(g["away_score"]) + leg["line"] - float(g["home_score"])
            leg["result"] = "win" if margin > 0 else "loss" if margin < 0 else "push"
            leg["actual"] = f"{away} {g['away_score']}, {home} {g['home_score']}"
            changed = True
            continue
        if stats_rows is None:
            continue
        wk = [r for r in stats_rows if r.get("season_type") == "REG" and int(r["week"]) == week]
        if not any(team(r["team"]) in (home, away) for r in wk):
            continue                                    # stats for this game not posted yet
        row = next((r for r in wk if norm(r["player_display_name"]) == norm(leg["player"])
                    and team(r["team"]) in (home, away)), None)
        if row is None:
            leg["result"], leg["actual"] = "void", "did not play"
        else:
            val = float(row.get(STAT_COL[leg["market"]]) or 0)
            leg["actual"] = f"{val:g}"
            leg["result"] = "win" if val < leg["line"] else "loss" if val > leg["line"] else "push"
        changed = True
    if changed:
        res = [l.get("result") for l in entry["legs"]]
        if "loss" in res:
            entry["status"] = "lost"
        elif all(res):
            entry["status"] = "won" if "win" in res else "void"
        entry.update(price_parlay(entry["legs"]))
    return changed


# ------------------------------------------------------------------ commands

def load(path: Path, default):
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return default


def archive(cur: dict, history_path: Path) -> None:
    hist = load(history_path, {"weeks": []})
    key = (cur.get("season"), cur.get("week"))
    hist["weeks"] = [w for w in hist["weeks"] if (w.get("season"), w.get("week")) != key] + [cur]
    hist["weeks"].sort(key=lambda w: (w.get("season") or 0, w.get("week") or 0))
    history_path.write_text(json.dumps(hist, indent=1))


def cmd_pick(a) -> None:
    out, hist = Path(a.out), Path(a.history)
    now = dt.datetime.now(dt.timezone.utc)
    cur = load(out, None)
    if cur and cur.get("legs") and not a.force and cur.get("generated_at", "")[:10] >= (now - dt.timedelta(days=4)).date().isoformat():
        print(f"parlay for week {cur.get('week')} already picked at {cur['generated_at']} - skipping (use --force)")
        return
    if not os.environ.get("ODDS_API_KEY"):
        print("ODDS_API_KEY not set - no parlay")
        return
    horizon = now + dt.timedelta(days=3)
    events = api_get("/odds", {"bookmakers": "draftkings", "markets": "spreads"})
    events = [e for e in events if now < dt.datetime.fromisoformat(e["commence_time"].replace("Z", "+00:00")) <= horizon]
    spreads = spread_legs(events, now)
    used = {l["game"] for l in spreads[:MAX_LEGS]}
    props = []
    if len(spreads) < MAX_LEGS:
        for ev in events:
            g = f"{team(ev['away_team'])}@{team(ev['home_team'])}"
            if g in used:
                continue
            try:
                props += prop_legs(api_get(f"/events/{ev['id']}/odds", {"bookmakers": "draftkings", "markets": ",".join(PROP_MARKETS)}))
            except Exception as e:  # one game's props missing must not sink the card
                print(f"  props for {g} skipped: {e}")
    legs = choose(spreads, props)
    for l in legs:
        l["result"] = None
    try:
        season, week = season_week(_csv(GAMES_CSV), legs) if legs else (None, None)
    except Exception as e:
        print(f"  nflverse schedule unavailable ({e}); week left blank")
        season, week = None, None
    new = {"season": season, "week": week, "generated_at": now.isoformat(timespec="seconds"), "book": "DraftKings",
           "status": "open" if len(legs) == MAX_LEGS else "short", "legs": legs, **price_parlay(legs)}
    for l in legs:
        print(f"  {l['game']:<9} {l['pick']:<28} {l['detail']:<14} {l['price']:+d}")
    print(f"  {len(legs)} legs, parlay {new['american']:+d} ({new['decimal']}x)")
    if a.dry_run:
        return
    if cur and cur.get("legs") and (cur.get("season"), cur.get("week")) != (season, week):
        archive(cur, hist)                              # last week's card moves to the record (graded or not)
    out.write_text(json.dumps(new, indent=1))


def cmd_grade(a) -> None:
    out, hist_path = Path(a.out), Path(a.history)
    cur = load(out, None)
    hist = load(hist_path, {"weeks": []})
    todo = [e for e in ([cur] if cur else []) + hist["weeks"] if e.get("season") and any(not l.get("result") for l in e["legs"])]
    if not todo:
        print("nothing to grade")
        return
    games = _csv(GAMES_CSV)
    stats = {}
    for s in {e["season"] for e in todo}:
        try:
            stats[s] = _csv(STATS_CSV.format(season=s), gz=True)
        except Exception as e:
            print(f"  nflverse stats {s} unavailable ({e}); props wait")
            stats[s] = None
    changed = False
    for e in todo:
        if grade_legs(e, games, stats.get(e["season"])):
            changed = True
            print(f"  week {e['week']}: {e['status']} - " + ", ".join(f"{l['pick']} {l.get('result') or '-'}" for l in e["legs"]))
    if changed:
        if cur:
            out.write_text(json.dumps(cur, indent=1))
        hist_path.write_text(json.dumps(hist, indent=1))
        if cur and cur.get("status") in ("won", "lost", "void"):
            archive(cur, hist_path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["pick", "grade"])
    ap.add_argument("--out", default=str(OUT))
    ap.add_argument("--history", default=str(HISTORY))
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    cmd_pick(a) if a.cmd == "pick" else cmd_grade(a)


if __name__ == "__main__":
    main()
