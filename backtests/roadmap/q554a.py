"""Q554a: slate-level view of g1.0 vs k3d20 (q550 5-seed frame): per slate mean diff, wins per year, and metrics without the best slate."""
import numpy as np, pandas as pd, sys
df = pd.read_pickle(sys.argv[1] if len(sys.argv) > 1 else "/home/user/q182/q550_5s.pkl"); df = df[df.yr.isin(["2024", "2025"]) & (df.n >= 100000)]
A, B = (sys.argv[2] if len(sys.argv) > 2 else "g1.0"), "k3d20"
K = df[df.arm == B].set_index(["date", "seed", "draw"]); O = df[df.arm == A].set_index(["date", "seed", "draw"])
for met in ("g10", "p10", "prize", "mp", "c1k"):
    j = (O[met] - K[met]).dropna(); s = j.groupby(level=0).mean(); y = s.index.str[:4]
    for yy in ("2024", "2025"):
        v = s[y == yy]; wo = v.drop(v.idxmax()) if met in ("prize", "g10", "c1k") else v
        t = lambda x: x.mean() / (x.std() / np.sqrt(len(x))) if x.std() > 0 else 0
        print(f"{met:5s} {yy}: slates {len(v)}, {A} ahead on {(v > 0).sum()}, behind {(v < 0).sum()}, mean {v.mean():+.4f} (t {t(v):+.1f}); w/o best slate {wo.mean():+.4f} (t {t(wo):+.1f})")
