"""Q424 power, shift null: our own Sundays with the edge removed (pct shifted down by lab mean - .5; top-1% counts thinned to the field rate; ROI scaled to .87) keeps our week-to-week correlation."""
import sys, numpy as np, pandas as pd
df = pd.read_pickle(f"/home/user/q182/q424_{sys.argv[1] if len(sys.argv) > 1 else 'props'}.pkl"); df["key"] = df.date + "_" + df.seed.astype(str)
S = df.groupby("key").agg(mp=("mp", "sum"), t1=("t1", "sum"), m=("m", "sum"), c=("m", "size")); rng = np.random.default_rng(424)
e = df.mp.mean() - .5; mu = df.m.mean(); q = np.stack(df.nt1).mean() / df.t1.mean()
print(f"{sys.argv[1:]} Sundays {len(S)}, edge pct {e:+.3f}, top-1% ratio {1/q:.2f}x, ROI mult {mu:.2f}; per-Sunday sd of mean pct {(S.mp/S.c).std():.3f}")
for N in (4, 8, 16):
    ix = rng.integers(len(S), size=(20000, N)); c = S.c.values[ix].sum(1); mp = S.mp.values[ix].sum(1) / c; t1 = S.t1.values[ix]; roi = S.m.values[ix].sum(1) / c
    W = {"lab": (mp, t1.sum(1) / c, roi - 1), "half": (mp - e / 2 * 1, rng.binomial(t1, (1 + q) / 2).sum(1) / c, roi * (1 + (.87 / mu - 1) / 2) - 1), "none": (mp - e, rng.binomial(t1, q).sum(1) / c, roi * .87 / mu - 1)}
    s = f"N {N:2d}"
    for j, k in enumerate(("pct", "top1/room", "roi")):
        th = np.quantile(W["lab"][j], .10); s += f" | {k}: thr {th:.3f} power none {np.mean(W['none'][j] < th):.2f} half {np.mean(W['half'][j] < th):.2f}"
    print(s)
