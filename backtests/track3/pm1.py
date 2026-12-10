"""PM1 (Alex 12/10 "do the research now"): sharpen propped QB/WR/TE means for stack ranking. Player-week set from the 7 AM props
history (2024-26) with the live props formula (jobs/props.py: complete -> fill_receiving -> raw_points -> calibrated) and nflverse DK
actuals. Writes /home/user/stk/pm1.pkl with every line, the anytime-TD prob and ladder-free features."""
import sys, pandas as pd, numpy as np
sys.path.insert(0, "/home/user/gridiron-sim/jobs"); import props as P  # noqa
from common import norm_name  # noqa
PH = "/home/user/gridiron-sim/data/props_hist/"; TF = {"LA": "LAR", "JAC": "JAX", "WSH": "WAS"}
FILES = {2024: ["props_2024_7am_full.csv.gz"], 2025: ["props_2025_7am_core.csv.gz", "props_2025_7am_extra.csv.gz"], 2026: ["props_2026_7am_full.csv.gz"]}
def dk(d):
    f = lambda c: d[c].fillna(0) if c in d else 0
    return (.04*f("passing_yards")+4*f("passing_tds")-f("passing_interceptions")+.1*f("rushing_yards")+6*f("rushing_tds")+f("receptions")+.1*f("receiving_yards")+6*f("receiving_tds")
            -f("sack_fumbles_lost")-f("rushing_fumbles_lost")-f("receiving_fumbles_lost")+2*(f("passing_2pt_conversions")+f("rushing_2pt_conversions")+f("receiving_2pt_conversions"))
            +3*(f("passing_yards") >= 300)+3*(f("rushing_yards") >= 100)+3*(f("receiving_yards") >= 100))
rows = []
for y, fl in FILES.items():
    raw = pd.concat([pd.read_csv(PH + f, dtype={"point": float}) for f in fl]); raw = raw[raw.market.str.startswith("player_") & ~raw.market.str.contains("alternate")]
    raw["key"] = raw.player.astype(str).map(norm_name)
    for wk, g in raw.groupby("week"):
        col = P.collect((r.player, r.market, r.label, r.price, (None if pd.isna(r.point) else r.point), r.bookmaker) for r in g.itertuples())
        for k, (lines, td) in col.items(): rows.append(dict(season=y, week=int(wk), key=k, lines=lines, td=td))
D = pd.DataFrame(rows); ST = []
for y in (2024, 2025, 2026):
    d = pd.read_csv(f"/home/user/nfv/spw{y}.csv.gz", low_memory=False); d = d[(d.season_type == "REG") & d.position.isin(["QB", "WR", "TE", "RB"])].copy()
    d["team"] = d.team.map(lambda t: TF.get(t, t)); d["dk"] = dk(d); d["key"] = d.player_display_name.map(norm_name); ST.append(d)
ST = pd.concat(ST, ignore_index=True)
M = D.merge(ST[["season", "week", "key", "position", "team", "opponent_team", "dk", "game_id"]], on=["season", "week", "key"], how="inner").drop_duplicates(["season", "week", "key"])
def live(r):
    if not P.complete(r.position, r.lines): return np.nan
    return P.calibrated(r.position, P.raw_points(P.fill_receiving(r.position, r.lines), r.td))
M["live"] = M.apply(live, axis=1)
for m in ("pass_yds", "pass_tds", "rush_yds", "reception_yds", "receptions", "pass_attempts", "pass_completions", "pass_interceptions", "rush_attempts"):
    M[m] = M.lines.map(lambda L, m=m: float(L.get("player_" + m, np.nan)))
G = pd.read_csv("/home/user/q616/games.csv"); G = G[G.season >= 2024]
gl = {}
for g in G.itertuples():
    for t, sgn in ((g.home_team, 1), (g.away_team, -1)): gl[(g.season, g.week, TF.get(t, t))] = (g.total_line, g.total_line / 2 + sgn * g.spread_line / 2, g.gameday, g.gametime, g.weekday)
for j, c in enumerate(("tot", "imp", "gameday", "gametime", "weekday")): M[c] = [gl.get((a, b, t), (np.nan,) * 5)[j] for a, b, t in zip(M.season, M.week, M.team)]
M["tdp"] = M.td.map(lambda t: t if isinstance(t, (int, float)) else np.nan)
ST.to_pickle("/home/user/stk/st.pkl"); M.drop(columns=["lines", "td"]).to_pickle("/home/user/stk/pm1.pkl")
print(M.groupby(["season", "position"]).live.apply(lambda s: s.notna().sum()).unstack().to_string()); print(M[["pass_yds", "rush_yds", "reception_yds", "receptions", "tdp"]].describe().round(2).to_string())
print(M.iloc[0].lines, M.iloc[0].td)
