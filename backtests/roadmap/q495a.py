"""Q495 analysis: Sun-Mon ranking arms, per year: ROI (room-weighted), w/o best slate, field pct, top-1% count per room; paired vs k3 slate-clustered; re-draw control; top-11 stability."""
import numpy as np, pandas as pd, itertools
df = pd.read_pickle("/home/user/q182/q495.pkl"); df = df[df.yr.isin(["2024", "2025"])]
def roi(g):
    t = g.groupby("date").prize.sum(); c = g.groupby("date").size() * 60; return t.sum() / c.sum() - 1, (t.sum() - t.max()) / (c.sum() - c[t.idxmax()]) - 1
for arm, g in df.groupby("arm"):
    print(f"{arm:6s} " + " | ".join(f"{y} roi {roi(h)[0]:+.0%} (w/o {roi(h)[1]:+.0%}) pct {h.mp.mean():.3f} t1 {h.t1.mean():.2f}" for y, h in g.groupby("yr")) + f" | pooled {roi(g)[0]:+.0%} ({roi(g)[1]:+.0%}) | per set " + " ".join(f"{roi(h)[0]:+.0%}" for _, h in g.groupby("draw")))
def tst(j): s = j.groupby(level=0).mean(); return s.mean() / (s.std() / np.sqrt(len(s)))
key = ["date", "seed", "draw", "cid", "n"]
K = df[df.arm == "k3"].groupby(key)[["prize", "mp", "t1"]].mean()
for arm in ("mean", "k1", "k2", "k4", "p99", "pb1.2"):
    O = df[df.arm == arm].groupby(key)[["prize", "mp", "t1"]].mean(); yr = O.index.get_level_values(0).str[:4]
    print(f"{arm:6s}-k3: " + " | ".join(f"{y} pct {(O.mp - K.mp)[yr == y].mean():+.3f} (t {tst((O.mp - K.mp)[yr == y]):+.1f}) prize {(O.prize - K.prize)[yr == y].mean():+.1f} (t {tst((O.prize - K.prize)[yr == y]):+.1f})" for y in ("2024", "2025")))
Kr = df[df.arm == "k3"].groupby(["date", "seed", "cid", "n", "draw"])[["mp", "prize"]].mean().unstack("draw")
for t in ("t2", "t3"): print(f"control k3 {t}-t1: pct {(Kr[('mp', t)] - Kr[('mp', 't1')]).mean():+.3f} (t {tst((Kr[('mp', t)] - Kr[('mp', 't1')]).dropna()):+.1f}) prize {(Kr[('prize', t)] - Kr[('prize', 't1')]).mean():+.1f} (t {tst((Kr[('prize', t)] - Kr[('prize', 't1')]).dropna()):+.1f})")
u = df.drop_duplicates(["date", "seed", "draw", "arm"])
for arm, g in u.groupby("arm"):
    ov = [len(set(map(tuple, a.top11)) & set(map(tuple, b.top11))) for _, h in g.groupby(["date", "seed"]) for (_, a), (_, b) in itertools.combinations(h.iterrows(), 2)]
    print(f"{arm:6s} top-11 overlap {np.mean(ov):.2f}")
