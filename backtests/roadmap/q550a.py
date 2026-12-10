"""Q550 analysis: per arm x year; paired vs k3d20 (slate-clustered t); re-draw control: k3d20 picked on t2/t3 vs t1."""
import numpy as np, pandas as pd, sys
df = pd.read_pickle(sys.argv[1] if len(sys.argv) > 1 else "/home/user/q182/q550.pkl"); df = df[df.yr.isin(["2024", "2025"]) & (df.n >= 100000)]
df["roi"] = df.prize / 60 - 1; M = [c for c in ["p10", "p1", "g10", "top10", "win", "c1k", "c01", "prize", "mp", "nqb"] if c in df]
print("slates", df.date.nunique()); print(df.groupby(["arm", "yr"])[M].mean().round(4).to_string())
def tst(j): s = j.groupby(level=0).mean(); return s.mean() / (s.std() / np.sqrt(len(s))) if s.std() > 0 else 0
B = sorted(set(df.arm))[0] if "k3d20" not in set(df.arm) else "k3d20"
K = df[df.arm == B].set_index(["date", "seed", "draw"])
for arm in sorted(set(df.arm) - {B}):
    O = df[df.arm == arm].set_index(["date", "seed", "draw"])
    for met in ("p10", "p1", "g10", "c1k", "prize", "mp"):
        j = (O[met] - K[met]).dropna(); y = O.yr.reindex(j.index)
        print(f"{arm:8s} - {B} {met:5s}: " + " | ".join(f"{yy} {j[y == yy].mean():+.4f} (t {tst(j[y == yy]):+.1f})" for yy in ("2024", "2025")))
Kr = df[df.arm == B].pivot_table(index=["date", "seed"], columns="draw", values=["g10", "prize", "mp", "c1k"])
for met in ("g10", "c1k", "prize", "mp"):
    print(f"control {B} t2/t3 - t1 {met}: " + " ".join(f"{(Kr[(met, t)] - Kr[(met, 't1')]).mean():+.3f} (t {tst((Kr[(met, t)] - Kr[(met, 't1')]).dropna()):+.1f})" for t in ("t2", "t3")))
