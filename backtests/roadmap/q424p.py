"""Q424 power: unit = one Sunday (date x seed, all its $3 20-max rooms). Threshold = lab-edge p10 of the N-Sunday average; power = P(no-edge / half-edge world below it)."""
import sys, numpy as np, pandas as pd
df = pd.read_pickle(f"/home/user/q182/q424_{sys.argv[1] if len(sys.argv) > 1 else 'props'}.pkl"); df["key"] = df.date + "_" + df.seed.astype(str)
G = list(df.groupby("key")); rng = np.random.default_rng(424); mu = df.m.mean()
print(f"Sundays {len(G)}, rooms/Sunday {np.mean([len(g) for _, g in G]):.1f}, lab mean pct {df.mp.mean():.3f}, top-1% per room {df.t1.mean():.2f} (null {np.stack(df.nt1).mean():.2f}), ROI mult {mu:.2f}")
def sunday(g, w):  # w = edge share (1 lab, .5 half, 0 none); null draw picked at random per room
    j = rng.integers(200, size=len(g)); nmp = np.array([x[k] for x, k in zip(g.nmp, j)]); nt1 = np.array([x[k] for x, k in zip(g.nt1, j)])
    mp = w * g.mp.values + (1 - w) * nmp; t1 = g.t1.values if w == 1 else (nt1 if w == 0 else np.where(rng.random(len(g)) < .5, g.t1.values, nt1))
    m = g.m.values * ((1 + (mu - 1) * w) if w < 1 else mu) / mu if w < 1 else g.m.values
    if w == 0: m = g.m.values * .87 / mu
    return mp.sum(), t1.sum(), m.sum(), len(g)
for N in (4, 8, 16):
    out = {}
    for nm, w in (("lab", 1), ("half", .5), ("none", 0)):
        R = np.array([[sunday(G[i][1], w) for i in rng.integers(len(G), size=N)] for _ in range(4000)])  # (sims, N, 4)
        c = R[:, :, 3].sum(1); out[nm] = dict(pct=R[:, :, 0].sum(1) / c, top1=R[:, :, 1].sum(1) / c, roi=R[:, :, 2].sum(1) / c - 1)
    s = f"N {N:2d}"
    for k in ("pct", "top1", "roi"):
        th = np.quantile(out["lab"][k], .10); s += f" | {k}: thr {th:.3f} power none {np.mean(out['none'][k] < th):.2f} half {np.mean(out['half'][k] < th):.2f}"
    print(s)
