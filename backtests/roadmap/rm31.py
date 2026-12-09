"""RM31 (Q110 TNF + Q108 weather, game and position level). nfldata games.csv (closing lines, weekday, rest, roof, temp, wind)
+ nflverse stats_player_week 2022-25 (DK points rebuilt: PPR + DK bonuses). Paths as argv: games.csv, stats dir.
Q110: actual - closing total for TNF vs Sunday (2010-26); per position, DK points per Vegas-implied team point, TNF vs Sunday.
Q108: outdoor games by wind band and cold: actual - closing total; QB/WR/TE DK per implied point."""
import sys, numpy as np, pandas as pd
G, SD = sys.argv[1], sys.argv[2]
g = pd.read_csv(G); g = g[(g.game_type == "REG") & g.total.notna() & g.total_line.notna()].copy(); g["d"] = g.total - g.total_line
s = pd.concat([pd.read_csv(f"{SD}/stats_{y}.csv.gz", low_memory=False) for y in (2022, 2023, 2024, 2025)]); s = s[s.season_type == "REG"]
f = lambda c: s[c].fillna(0) if c in s else 0
s["dk"] = (f("passing_yards") * .04 + f("passing_tds") * 4 - f("passing_interceptions") + f("rushing_yards") * .1 + f("rushing_tds") * 6
           + f("receptions") + f("receiving_yards") * .1 + f("receiving_tds") * 6 - f("rushing_fumbles_lost") - f("receiving_fumbles_lost") - f("sack_fumbles_lost")
           + 2 * (f("passing_2pt_conversions") + f("rushing_2pt_conversions") + f("receiving_2pt_conversions"))
           + 3 * (f("passing_yards") >= 300) + 3 * (f("rushing_yards") >= 100) + 3 * (f("receiving_yards") >= 100))
gg = g[g.season.between(2022, 2025)].copy()
gg["home_imp"] = gg.total_line / 2 + gg.spread_line / 2; gg["away_imp"] = gg.total_line / 2 - gg.spread_line / 2
rows = []
for r in gg.itertuples():
    for t, imp in ((r.home_team, r.home_imp), (r.away_team, r.away_imp)): rows.append((r.game_id, t, imp, r.weekday, r.week, r.roof, r.temp, r.wind))
T = pd.DataFrame(rows, columns=["game_id", "team", "imp", "weekday", "week", "roof", "temp", "wind"])
s["team"] = s["team"].replace({"LA": "LA"}); P = s[s.position.isin(["QB", "RB", "WR", "TE"])].groupby(["game_id", "team", "position"]).dk.sum().unstack(fill_value=0).reset_index()
T = T.merge(P, on=["game_id", "team"], how="inner")
print(f"team-games matched {len(T)} of {len(rows)}")
def rep(lab, m):
    x = T[m]; out = [f"{lab:24s} n {len(x):4d}"]
    for p in ("QB", "RB", "WR", "TE"):
        rt = x[p] / x.imp; out.append(f"{p} {rt.mean():.3f}±{rt.std()/np.sqrt(len(x)):.3f}")
    tot = (x[["QB", "RB", "WR", "TE"]].sum(1) / x.imp); out.append(f"all {tot.mean():.3f}±{tot.std()/np.sqrt(len(x)):.3f}"); print("  ".join(out))
print("\nQ110: DK points per implied team point, 2022-25")
rep("Sunday", T.weekday == "Sunday"); rep("Thursday (wk>1)", (T.weekday == "Thursday") & (T.week > 1)); rep("Monday", T.weekday == "Monday")
print("\nQ108: games, actual - closing total (2010-26, outdoors = roof outdoors/open)")
o = g[g.roof.isin(["outdoors", "open"]) & g.wind.notna()]
for lab, m in (("wind 0-9", o.wind < 10), ("wind 10-14", o.wind.between(10, 14)), ("wind 15+", o.wind >= 15), ("temp < 32F", o.temp < 32), ("dome/closed", None)):
    x = g[g.roof.isin(["dome", "closed"])].d if m is None else o[m].d
    print(f"  {lab:12s} n {len(x):4d} actual-total {x.mean():+.2f} se {x.std()/np.sqrt(len(x)):.2f}")
print("\nQ108: DK per implied point by weather, 2022-25 (nfldata temp/wind are filled for outdoor games)")
out = T.roof.isin(["outdoors", "open"]) & T.wind.notna()
rep("dome/closed", T.roof.isin(["dome", "closed"])); rep("outdoor wind 0-9", out & (T.wind < 10)); rep("outdoor wind 10-14", out & T.wind.between(10, 14)); rep("outdoor wind 15+", out & (T.wind >= 15)); rep("outdoor temp < 32F", out & (T.temp < 32))
