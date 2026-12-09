"""Q213 (roadmap, game theory): does payout shape pick rooms? Every real classic board on the 32 t375 Sundays (q145.pkl: our live 20 /
next 20 merged into the real field). Room shape from the board's own payouts: 1st-prize share of the pool, share of entries paid,
top-1% share of pool. ROI of the live 20 by shape tercile within cap/fee class, 2024 | 2025."""
import os, gzip, json, numpy as np, pandas as pd
d = pd.read_pickle("q145.pkl"); shp = {}
for cid in d.cid.unique():
    z = json.load(gzip.open(f"/home/user/lb/leaderboards/nfl/contest_{cid}.json.gz")); pay = np.sort([float(l.get("payout") or 0) for l in z["lineups"]])[::-1]
    pool = pay.sum(); n = len(pay); shp[cid] = dict(top=pay[0] / pool, paid=(pay > 0).mean(), top1pct=pay[: max(1, n // 100)].sum() / pool)
s = pd.DataFrame(shp).T; d = d.join(s, on="cid"); d["yr"] = d.date.str[:4]
x = d[(d.arm == "live20")].copy(); pd.set_option("display.width", 200)
print(s.describe().round(3).to_string())
for col in ("top", "top1pct", "paid"):
    x["b"] = pd.qcut(x[col], 3, labels=["low", "mid", "high"])
    t = x.groupby(["b", "yr"], observed=True).apply(lambda g: g.prize.sum() / g.cost.sum() - 1).unstack().round(3)
    t2 = x[(x.cap == 20) & (x.fee == 3)].groupby(["b", "yr"], observed=True).apply(lambda g: g.prize.sum() / g.cost.sum() - 1).unstack().round(3)
    print(f"\nROI of live 20 by {col} tercile (all rooms)\n{t.to_string()}\n same, $3 20-max rooms only\n{t2.to_string()}")
