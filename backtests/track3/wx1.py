"""WX1: weather as a boom signal. Propped WR/RB/TE (7 AM props, live formula mean), boom = DK >= max(2x mean, 15). nflverse games.csv
wind / temp / roof (closing-time weather). Boom rate by condition, 2024 vs 2025-26, and the mean residual."""
import numpy as np, pandas as pd
M = pd.read_pickle("/home/user/stk/pm1.pkl"); G = pd.read_csv("/home/user/q616/games.csv"); G = G[G.season >= 2024]; TF = {"LA": "LAR", "JAC": "JAX", "WSH": "WAS"}
w = {}
for g in G.itertuples():
    for t in (g.home_team, g.away_team): w[(g.season, g.week, TF.get(t, t))] = (g.roof, g.wind, g.temp)
M = M[M.position.isin(["WR", "RB", "TE"]) & M.live.notna() & (M.live >= 4)].copy()
M[["roof", "wind", "temp"]] = [w.get(k, (np.nan,) * 3) for k in zip(M.season, M.week, M.team)]
M["boom"] = (M.dk >= np.maximum(2 * M.live, 15)).astype(float); M["res"] = M.dk - M.live; M["yr"] = np.where(M.season == 2024, "2024", "2025-26")
M["cond"] = np.select([M.roof.isin(["dome", "closed"]), M.wind >= 15, M.temp <= 32, M.wind.notna()], ["dome", "wind15+", "cold<=32", "outdoor calm"], "unknown")
print(M.groupby(["cond", "yr"]).agg(n=("boom", "size"), boom=("boom", "mean"), res=("res", "mean")).round(3).unstack().to_string())
