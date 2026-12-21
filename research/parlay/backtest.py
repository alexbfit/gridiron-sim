"""
Parlay of the week: backtest of the 4-leg rule that jobs/parlay.py picks live.

  python research/parlay/backtest.py [--cache /tmp/parlay_cache] [--out web/data/parlay_backtest.json]

Data
  - DraftKings Sunday 7 AM player props, 2024 wk1-18, 2025 wk1-18, 2026 wk1-3 (data/props_hist, The Odds API).
  - nflverse games.csv (closing spreads + scores, 2006-2026) and nflverse weekly player stats (prop results).

Split
  - Game-line legs: rules chosen on 2006-2017, checked on 2018-2023 and 2024-2026.
  - Prop legs: rules chosen on 2024, checked on 2025 and 2026 wk1-3.

The rule (fixed before the test seasons were looked at)
  1. Every road divisional underdog against the spread (DraftKings, about -110).
  2. Fill up to 4 legs with DraftKings unders priced -135 to +100, one leg per game, never a game already used:
     first QB passing attempts, then RB rushing attempts; inside a tier the cheapest juice first.
Pushes drop the leg (the parlay pays on the rest); a player who doesn't play voids the leg, as the books do.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "jobs"))
from common import norm_name  # noqa: E402
from props import NAME_TO_ABBR  # noqa: E402

NFLVERSE = "https://github.com/nflverse/nflverse-data/releases/download/stats_player/stats_player_week_{y}.csv.gz"
GAMES = "https://raw.githubusercontent.com/nflverse/nfldata/master/data/games.csv"
PROPS = {2024: ["props_2024_7am_full.csv.gz"], 2025: ["props_2025_7am_core.csv.gz", "props_2025_7am_extra.csv.gz"],
         2026: ["props_2026_7am_full.csv.gz"]}
TF = {"LA": "LAR", "JAC": "JAX", "WSH": "WAS", "OAK": "LV"}
fix = lambda t: TF.get(t, t)  # noqa: E731
PROP_TIERS = {("pass_attempts", "QB"): 2, ("rush_attempts", "RB"): 1}
MIN_PRICE, MAX_PRICE = -135, 100
SPREAD_DEC = 1 + 100 / 110


def fetch(url: str, path: Path) -> Path:
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(url, timeout=120) as r:
            path.write_bytes(r.read())
    return path


def load_games(cache: Path) -> pd.DataFrame:
    g = pd.read_csv(fetch(GAMES, cache / "games.csv"))
    g = g[(g.game_type == "REG") & g.result.notna() & (g.season >= 2006)].copy()
    g["home_team"] = g.home_team.map(fix)
    g["away_team"] = g.away_team.map(fix)
    # spread_line > 0: home favoured. Road dog covers when the home margin is under the spread.
    g["road_cov"] = np.where(g.result == g.spread_line, np.nan, (g.result < g.spread_line).astype(float))
    g["road_div_dog"] = (g.div_game == 1) & (g.spread_line > 0)
    return g


def load_prop_sides(cache: Path) -> pd.DataFrame:
    raw = []
    for y, files in PROPS.items():
        for f in files:
            d = pd.read_csv(ROOT / "data" / "props_hist" / f, dtype={"point": float})
            d["season"] = y
            raw.append(d)
    raw = pd.concat(raw, ignore_index=True)
    raw = raw[(raw.bookmaker == "DraftKings") & raw.market.isin(["player_pass_attempts", "player_rush_attempts"])
              & raw.label.isin(["Over", "Under"])].copy()
    raw["market"] = raw.market.str.replace("player_", "")
    raw["key"] = raw.player.astype(str).map(norm_name)
    raw["home"] = raw.home_team.map(NAME_TO_ABBR).map(fix)
    raw["away"] = raw.away_team.map(NAME_TO_ABBR).map(fix)
    raw["dec"] = np.where(raw.price > 0, 1 + raw.price / 100, 1 + 100 / (-raw.price))
    u = raw[raw.label == "Under"].drop_duplicates(["season", "week", "game_id", "key", "market"])
    st = []
    for y in PROPS:
        d = pd.read_csv(fetch(NFLVERSE.format(y=y), cache / f"spw{y}.csv.gz"), low_memory=False)
        d = d[d.season_type == "REG"]
        st.append(pd.DataFrame({"season": d.season, "week": d.week, "key": d.player_display_name.fillna("").map(norm_name),
                                "team": d.team.map(fix), "position": d.position,
                                "pass_attempts": d.attempts.fillna(0), "rush_attempts": d.carries.fillna(0)}))
    st = pd.concat(st).drop_duplicates(["season", "week", "key"])
    act = st.melt(id_vars=["season", "week", "key", "team", "position"], value_vars=["pass_attempts", "rush_attempts"],
                  var_name="market", value_name="actual")
    m = u.merge(act, on=["season", "week", "key", "market"], how="left")
    m = m[m.team.isna() | (m.team == m.home) | (m.team == m.away)]
    m["won"] = np.where(m.actual.isna(), np.nan, np.where(m.actual == m.point, np.nan, (m.actual < m.point).astype(float)))
    return m


def week_legs(g: pd.DataFrame, P: pd.DataFrame, season: int, week: int) -> list[dict]:
    legs, used = [], set()
    for r in g[(g.season == season) & (g.week == week) & g.road_div_dog].sort_values("gameday").itertuples():
        legs.append({"kind": "spread", "desc": f"{r.away_team} +{r.spread_line:g} at {r.home_team}", "dec": SPREAD_DEC,
                     "won": None if r.road_cov != r.road_cov else int(r.road_cov)})
        used.add(frozenset([r.home_team, r.away_team]))
        if len(legs) == 4:
            return legs
    d = P[(P.season == season) & (P.week == week) & P.won.notna() & (P.price >= MIN_PRICE) & (P.price <= MAX_PRICE)].copy()
    d["tier"] = [PROP_TIERS.get((m, p), 0) for m, p in zip(d.market, d.position)]
    d = d[d.tier > 0].sort_values(["tier", "dec"], ascending=False)
    for r in d.itertuples():
        game = frozenset([r.home, r.away])
        if game in used:
            continue
        legs.append({"kind": "prop", "desc": f"{r.player} under {r.point:g} {r.market.replace('_', ' ')} ({int(r.price):+d})",
                     "dec": float(r.dec), "won": int(r.won)})
        used.add(game)
        if len(legs) == 4:
            break
    return legs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", default="/tmp/parlay_cache")
    ap.add_argument("--out", default=str(ROOT / "web" / "data" / "parlay_backtest.json"))
    a = ap.parse_args()
    cache = Path(a.cache)
    g = load_games(cache)
    P = load_prop_sides(cache)

    # 1) leg-level, long history
    def rate(x):
        x = x.dropna()
        return {"n": int(len(x)), "win_pct": round(float(x.mean()), 3) if len(x) else None}
    periods = [("2006-2017 (rule chosen)", 2006, 2017), ("2018-2023 (test)", 2018, 2023), ("2024-2026 (test)", 2024, 2026)]
    rdd = g[g.road_div_dog]
    spread_rows = [{"period": p, **rate(rdd[(rdd.season >= lo) & (rdd.season <= hi)].road_cov)} for p, lo, hi in periods]
    all_dogs = g[g.spread_line > 0]
    spread_rows.append({"period": "all road dogs 2006-2026 (comparison)", **rate(all_dogs.road_cov)})

    prop_rows = []
    band = P[(P.price >= MIN_PRICE) & (P.price <= MAX_PRICE)]
    for (mk, pos), _ in PROP_TIERS.items():
        for lab, ys in [("2024 (rule chosen)", [2024]), ("2025-2026 (test)", [2025, 2026])]:
            d = band[(band.market == mk) & (band.position == pos) & band.season.isin(ys)]
            roi = np.where(d.won == 1, d.dec - 1, np.where(d.won == 0, -1, np.nan))
            prop_rows.append({"leg": f"{pos} {mk.replace('_', ' ')} under", "period": lab, **rate(d.won),
                              "roi": round(float(np.nanmean(roi)), 3) if len(d) else None})

    # 2) the weekly 4-leg parlay, every week with DraftKings props on file
    weeks = []
    for y in PROPS:
        for w in sorted(P[P.season == y].week.unique()):
            legs = week_legs(g, P, y, int(w))
            if len(legs) < 4:
                continue
            live = [l for l in legs if l["won"] is not None]
            hit = all(l["won"] == 1 for l in live)
            dec = float(np.prod([l["dec"] for l in live])) if live else 1.0
            weeks.append({"season": y, "week": int(w), "legs": legs, "leg_wins": sum(l["won"] == 1 for l in live),
                          "hit": bool(hit), "decimal": round(dec, 2), "profit_per_10": round(10 * (dec - 1) if hit else -10, 2)})
    W = pd.DataFrame(weeks)

    def summ(d):
        return {"weeks": int(len(d)), "parlays_hit": int(d.hit.sum()), "legs_won": int(d.leg_wins.sum()),
                "legs": int(sum(len(x) for x in d.legs)), "avg_decimal": round(float(d.decimal.mean()), 2),
                "profit_per_10": round(float(d.profit_per_10.sum()), 2), "staked": int(10 * len(d))}
    lp = float(np.mean([l["won"] for w in weeks for l in w["legs"] if l["won"] is not None]))
    out = {
        "built_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "rule": "Road divisional underdogs ATS, then DK unders -135 to +100: QB pass attempts, then RB rush attempts; one leg per game.",
        "spread_legs": spread_rows,
        "prop_legs": prop_rows,
        "parlay": {"2024 (rule chosen)": summ(W[W.season == 2024]), "2025-2026 (test)": summ(W[W.season >= 2025]), "all": summ(W)},
        "expected": {"leg_win_pct_needed_to_break_even_at_-110": 0.524,
                     "parlay_hit_pct_at_54pct_legs": round(0.54 ** 4, 3), "parlay_hit_pct_at_backtest_legs": round(lp ** 4, 3)},
        "weeks": weeks,
    }
    Path(a.out).write_text(json.dumps(out, indent=1))
    print(json.dumps({k: v for k, v in out.items() if k != "weeks"}, indent=1))


if __name__ == "__main__":
    main()
