"""Q508 analysis: PA (100K+) top-100 / top-1000 hits of the t3x4+8 20 (distinct lineups), p999 and pb1.25 vs k3, paired by (date, seed, draw), slate-clustered t; re-draw control = k3 on draw set dX vs k3 on d0 (same seed)."""
import numpy as np, pandas as pd
df = pd.read_pickle("/home/user/q182/q508.pkl"); df = df[df.yr.isin(["2024", "2025"]) & (df.n >= 100000)]
dist = lambda a: np.r_[a[:3], a[12:]]
df["c100"] = [int((dist(a) >= h).sum()) for a, h in zip(df.a, df.h100)]; df["c1k"] = [int((dist(a) >= h).sum()) for a, h in zip(df.a, df.h1k)]
df["any100"] = df.c100 > 0; df["g10"] = df.a.apply(max) - df.tenth; df["e100"] = df.a.apply(lambda a: ((a >= 0) * 1).sum()) * 0 + [((a >= h) * 1).sum() for a, h in zip(df.a, df.h100)]
print(f"PA slates {df.date.nunique()}, rows per arm {len(df[df.arm == 'k3'])}")
print(df.groupby(["arm", "yr"])[["c100", "any100", "e100", "c1k", "g10"]].mean().round(3).to_string())
def tstat(j):  # slate-clustered
    s = j.groupby(level=0).mean(); return s.mean() / (s.std() / np.sqrt(len(s)))
K = df[df.arm == "k3"].set_index(["date", "seed", "draw"])
for arm in ("p999", "pb1.25"):
    O = df[df.arm == arm].set_index(["date", "seed", "draw"])
    for met in ("c100", "e100", "c1k", "g10"):
        j = (O[met] - K[met]).dropna(); y = O.yr.reindex(j.index)
        print(f"{arm:6s} - k3 {met:4s}: " + " | ".join(f"{yy} {j[y == yy].mean():+.3f} (t {tstat(j[y == yy]):+.1f})" for yy in ("2024", "2025")) + f" | pooled {j.mean():+.3f} (t {tstat(j):+.1f})")
# re-draw control: k3 on d1/d2 minus k3 on d0
Kr = df[df.arm == "k3"].pivot_table(index=["date", "seed"], columns="draw", values=["c100", "e100", "g10"])
for met in ("c100", "e100", "g10"):
    for dn in ("d1", "d2"):
        j = (Kr[(met, dn)] - Kr[(met, "d0")]).dropna(); print(f"control k3 {dn}-d0 {met}: {j.mean():+.3f} (t {tstat(j):+.1f}), sd {j.std():.3f}")
