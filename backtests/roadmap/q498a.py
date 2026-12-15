"""Q498 analysis: PA rooms (n >= 100K) and all biggest rooms, per arm x year: best-entry gap to 10th/1st (real), realized top-10 / top-0.1% rooms, sim P(any of the 11 distinct beats real 10th), ROI. pb_r fit on one year, held out on the other."""
import sys, numpy as np, pandas as pd
df = pd.read_pickle("/home/user/q182/q498.pkl"); df = df[df.yr.isin(["2024", "2025"])]
MIN = int(sys.argv[1]) if len(sys.argv) > 1 else 100000; df = df[df.n >= MIN]
df["g10"] = df.a.apply(max) - df.tenth; df["g1"] = df.a.apply(max) - df.first; df["hit10"] = df.g10 >= 0
df["pany10"] = df.pb10.apply(lambda p: 1 - np.prod(1 - p[8:]))  # 11 distinct = positions 0,4,8 for top3 + 12.. ; use unique below
def pany(p): u = np.r_[p[:3], p[12:]]; return 1 - np.prod(1 - u)
df["pany10"] = df.pb10.apply(pany); df["pany1"] = df.pb1.apply(pany)
print(f"boards n >= {MIN}: slates {df.date.nunique()} ({df.groupby('yr').date.nunique().to_dict()})")
def summ(g): return pd.Series(dict(g10=g.g10.mean(), g10med=g.g10.median(), g1=g.g1.mean(), hit10=g.hit10.mean(), pany10=g.pany10.mean(), pany1=g.pany1.mean(), roi=g.prize.sum() / (60 * len(g)) - 1, pct=g.mp.mean()))
t = df.groupby(["arm", "yr"]).apply(summ).round(3); print(t.to_string())
# paired vs k3: per (date, seed, draw) difference in best gap to 10th
b = df[df.arm == "k3"].set_index(["date", "seed", "draw"])
for arm in sorted(df.arm.unique()):
    if arm == "k3": continue
    o = df[df.arm == arm].set_index(["date", "seed", "draw"]); j = (o.g10 - b.g10).dropna(); y = o.yr.reindex(j.index)
    s = " ".join(f"{yy} {j[y == yy].mean():+.2f} (t {j[y == yy].mean() / (j[y == yy].groupby(level=0).mean().std() / np.sqrt(j[y == yy].index.get_level_values(0).nunique())):+.1f})" for yy in ("2024", "2025"))
    print(f"{arm:7s} vs k3, best gap to 10th: {s}")
pb = df[df.arm.str.startswith("pb")]
for fit, hold in (("2024", "2025"), ("2025", "2024")):
    best = pb[pb.yr == fit].groupby("arm").g10.mean().idxmax(); print(f"pb fit {fit}: {best}; hold-out {hold} g10 {pb[(pb.yr == hold) & (pb.arm == best)].g10.mean():+.2f} vs k3 {df[(df.yr == hold) & (df.arm == 'k3')].g10.mean():+.2f}")
