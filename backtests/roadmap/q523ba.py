"""Q523 analysis (q516a copy): 10k-draw PA lab. Per arm x year: top-0.1%/top-1000 count of 11 distinct, gap to 10th, ROI, pct; paired vs k3 (slate-clustered t); re-draw control (k3 t2/t3 vs t1); top-11 stability (overlap across t1-t3, same seed)."""
import numpy as np, pandas as pd, itertools
from q279 import board, d
df = pd.read_pickle("/home/user/q182/q523b.pkl"); df = df[df.yr.isin(["2024", "2025"]) & (df.n >= 100000)]
dist = lambda a: np.r_[a[:3], a[12:]]; BC = {}
def pts_of(r):
    k = (r.cid, r.n)
    if k not in BC:
        me = d[d.contest_id == r.cid]; rooms = d[(d.slate_id == me.slate_id.iloc[0]) & (d.max_per_user == 20) & (d.entry_fee == 3)]
        BC[k] = [b for b in (board(c)[0] for c in rooms.contest_id) if len(b) == r.n][0]
    return BC[k]
df["c01"] = [int((dist(r.a) >= pts_of(r)[int(.001 * r.n) - 1]).sum()) for _, r in df.iterrows()]
df["c100"] = [int((dist(r.a) >= r.h100).sum()) for _, r in df.iterrows()]; df["any100"] = (df.c100 > 0).astype(float); df["c1k"] = [int((dist(r.a) >= r.h1k).sum()) for _, r in df.iterrows()]; df["g10"] = df.a.apply(max) - df.tenth; df["roi"] = df.prize / 60 - 1
print(df.groupby(["arm", "yr"]).agg(any100=("any100", "mean"), c100=("c100", "mean"), c01=("c01", "mean"), c1k=("c1k", "mean"), g10=("g10", "mean"), roi=("roi", "mean"), pct=("mp", "mean")).round(3).to_string())
def tst(j): s = j.groupby(level=0).mean(); return s.mean() / (s.std() / np.sqrt(len(s))) if s.std() > 0 else 0
K = df[df.arm == "k3"].set_index(["date", "seed", "draw"])
for arm in sorted(set(df.arm) - {"k3"}):
    O = df[df.arm == arm].set_index(["date", "seed", "draw"])
    for met in ("any100", "c01", "c1k", "g10", "prize"):
        j = (O[met] - K[met]).dropna(); y = O.yr.reindex(j.index)
        print(f"{arm:7s} - k3 {met:5s}: " + " | ".join(f"{yy} {j[y == yy].mean():+.3f} (t {tst(j[y == yy]):+.1f})" for yy in ("2024", "2025")) + f" | pooled {j.mean():+.3f} (t {tst(j):+.1f})")
Kr = df[df.arm == "k3"].pivot_table(index=["date", "seed"], columns="draw", values=["any100", "c01", "c1k", "g10", "prize"])
for met in ("any100", "c01", "c1k", "g10", "prize"):
    print(f"control k3 t2/t3 - t1 {met}: " + " ".join(f"{(Kr[(met, t)] - Kr[(met, 't1')]).mean():+.3f} (t {tst((Kr[(met, t)] - Kr[(met, 't1')]).dropna()):+.1f})" for t in ("t2", "t3")))
for arm, g in df.groupby("arm"):
    ov = [len(set(map(tuple, a.top11)) & set(map(tuple, b.top11))) for _, h in g.groupby(["date", "seed"]) for (_, a), (_, b) in itertools.combinations(h.iterrows(), 2)]
    print(f"{arm:7s} top-11 overlap across 10k re-draws: mean {np.mean(ov):.2f} of 11")
