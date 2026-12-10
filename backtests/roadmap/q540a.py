"""Q540 analysis: arm x field-size bucket x year: ROI (w/o best), field pct; mean - k3 paired by (date, seed, board n), slate-clustered."""
import sys, numpy as np, pandas as pd
df = pd.read_pickle(sys.argv[1] if len(sys.argv) > 1 else "/home/user/q182/q540.pkl"); df = df[df.yr.isin(["2024", "2025"])]
df["sz"] = pd.cut(df.n, [0, 2000, 10000, 100000, 1e9], labels=["<2K", "2-10K", "10-100K", "100K+"])
# average the k arms over draw sets so every arm is one row per (date, seed, n)
g = df.groupby(["sz", "yr", "date", "seed", "n", "arm"], observed=True)[["prize", "mp"]].mean().reset_index()
def roi(h):
    t = h.groupby("date").prize.sum(); c = h.groupby("date").size() * 60; return t.sum() / c.sum() - 1, (t.sum() - t.max()) / (c.sum() - c[t.idxmax()]) - 1
for sz, h in g.groupby("sz", observed=True):
    print(f"--- {sz}: rooms {h[h.arm == 'k3'].groupby(['date', 'n']).ngroups}, slates {h.date.nunique()}")
    for arm, q in h.groupby("arm"):
        print(f"  {arm:4s} " + " | ".join(f"{y} roi {roi(qq)[0]:+.0%} ({roi(qq)[1]:+.0%}) pct {qq.mp.mean():.3f}" for y, qq in q.groupby("yr")))
    K = h[h.arm == "k3"].set_index(["date", "seed", "n"]); M = h[h.arm == "mean"].set_index(["date", "seed", "n"]); j = (M.mp - K.mp).dropna(); y = M.yr.reindex(j.index)
    tt = lambda x: x.groupby(level=0).mean().mean() / (x.groupby(level=0).mean().std() / np.sqrt(x.index.get_level_values(0).nunique()))
    print("  mean-k3 pct: " + " | ".join(f"{yy} {j[y == yy].mean():+.3f} (t {tt(j[y == yy]):+.1f})" for yy in ("2024", "2025")))
