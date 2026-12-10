"""Q386b: shark tags by season from SaberSim sim_roi (users with >= 10 classic contests in season Y; top decile = shark), and each $3 20-max room's shark entry share using the OTHER season's tags (no leak)."""
import pandas as pd, numpy as np
U = pd.read_pickle("/home/user/q182/q386_users.pkl"); ix = pd.read_csv("/home/user/lb/contests_index.csv")[["contest_id", "date", "entries", "entry_fee", "max_per_user"]]
U = U.merge(ix, on="contest_id"); U["yr"] = np.where(U.date.str[5:7].astype(int) >= 8, U.date.str[:4].astype(int), U.date.str[:4].astype(int) - 1)
TAG = {}
for y in (2024, 2025):
    g = U[U.yr == y].groupby("u").agg(nc=("contest_id", "nunique"), sr=("sim_roi", "mean")); g = g[g.nc >= 10]
    TAG[y] = set(g.index[g.sr >= g.sr.quantile(.9)]); TAG[(y, "reg")] = set(g.index)
R = U[(U.entry_fee == 3) & (U.max_per_user == 20)].copy()
out = []
for cid, g in R.groupby("contest_id"):
    y = g.yr.iloc[0]; src = 2025 if y == 2024 else 2024   # 2024 rooms use 2025 tags, 2025/26 rooms use 2024 tags
    sh = g.u.isin(TAG[src]); reg = g.u.isin(TAG[(src, "reg")]); n = g.n.sum()
    out.append(dict(cid=cid, yr=y, NF=n, shark=(g.n[sh].sum()) / n, shark20=(g.n[sh & (g.n >= 20)].sum()) / n, regular=g.n[reg].sum() / n, maxent=(g.n[g.n >= 20].sum()) / n))
df = pd.DataFrame(out); df.to_pickle("/home/user/q182/q386_rooms.pkl"); print(df.groupby("yr")[["NF", "shark", "shark20", "regular", "maxent"]].describe().T.round(3).to_string())
