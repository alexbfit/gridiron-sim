"""Q499/Q500 analysis: per arm x year means; paired vs t3x4+8 (slate-clustered t); 2024-25 PA rooms (n >= 100K)."""
import numpy as np, pandas as pd
df = pd.read_pickle("/home/user/q182/q499.pkl"); df = df[df.yr.isin(["2024", "2025"]) & (df.n >= 100000)]
print("slates", df.date.nunique(), "rows", len(df))
M = ["pany10", "ev10", "any10", "solo10", "a10", "g10", "prize", "mp"]
print(df.groupby(["arm", "yr"])[M + ["lo3"]].mean().round(3).to_string())
def tst(j): s = j.groupby(level=0).mean(); return s.mean() / (s.std() / np.sqrt(len(s))) if s.std() > 0 else 0
K = df[df.arm == "t3x4+8"].set_index(["date", "seed", "draw"])
for arm in sorted(set(df.arm) - {"t3x4+8"}):
    O = df[df.arm == arm].set_index(["date", "seed", "draw"])
    for met in ("pany10", "ev10", "g10", "a10", "prize", "mp"):
        j = (O[met] - K[met]).dropna(); y = O.yr.reindex(j.index)
        print(f"{arm:10s} - t3x4+8 {met:6s}: " + " | ".join(f"{yy} {j[y == yy].mean():+.4f} (t {tst(j[y == yy]):+.1f})" for yy in ("2024", "2025")) + f" | pooled {j.mean():+.4f} (t {tst(j):+.1f})")
