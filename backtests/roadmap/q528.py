"""Q528: honest per-season odds of a $5K / $10K / $50K PA hit under the live plan (k3, t3x4+8, one PA room), from the 10k PA lab (q523 + q523b, 6 independent 10k sets x 5 seeds, 24 PA slates).
Measured: per room, count of distinct lineups in the real top 0.1% (c01). Places paying >= $X counted from the real PA ladders. Model: P(hit >= X per Sunday) = c01_rate x places(>=X)/top-0.1% places
(our lineups inside the top 0.1% land like the field). Intervals: exact Poisson on hit counts, with slates as the independent unit (seeds/sets of one slate are not independent)."""
import numpy as np, pandas as pd
from scipy import stats
from q279 import board, d
dist = lambda a: np.r_[a[:3], a[12:]]
df = pd.concat([pd.read_pickle("/home/user/q182/q523.pkl"), pd.read_pickle("/home/user/q182/q523b.pkl")]); df = df[df.yr.isin(["2024", "2025"]) & (df.n >= 100000) & (df.arm == "k3")]
BC = {}
def bd(r):
    k = (r.cid, r.n)
    if k not in BC:
        me = d[d.contest_id == r.cid]; rooms = d[(d.slate_id == me.slate_id.iloc[0]) & (d.max_per_user == 20) & (d.entry_fee == 3)]
        BC[k] = [b for b in (board(c) for c in rooms.contest_id) if len(b[0]) == r.n][0]
    return BC[k]
df["c01"] = [int((dist(r.a) >= bd(r)[0][int(.001 * r.n) - 1]).sum()) for _, r in df.iterrows()]
lad = pd.DataFrame([dict(cid=r.cid, n=r.n, top01=int(.001 * r.n), k5=(bd(r)[1] >= 5000).sum(), k10=(bd(r)[1] >= 10000).sum(), k50=(bd(r)[1] >= 50000).sum()) for _, r in df.drop_duplicates(["cid", "n"]).iterrows()])
print(f"PA ladders: top-0.1% places {lad.top01.mean():.0f}, places >= $5K {lad.k5.mean():.1f}, >= $10K {lad.k10.mean():.1f}, >= $50K {lad.k50.mean():.1f}")
print(f"realized max single-room prize across {len(df)} k3 runs: ${df.prize.max():,.0f} (no $5K+ payout)")
for yr in ("2024", "2025", "pooled"):
    g = df if yr == "pooled" else df[df.yr == yr]; ns = g.date.nunique(); per_slate = g.groupby("date").c01.mean(); hits = per_slate.sum()  # expected top-0.1% lineups per room, summed over slates
    rate = hits / ns; lo, hi = (stats.chi2.ppf(.025, 2 * hits) / 2 if hits > 0 else 0) / ns, stats.chi2.ppf(.975, 2 * (np.ceil(hits) + 1)) / 2 / ns
    s = f"{yr:6s} slates {ns:2d}: top-0.1% lineups per room {rate:.3f} (95% {lo:.3f}-{hi:.3f}) |"
    for X, col in ((5, "k5"), (10, "k10"), (50, "k50")):
        f = lad[col].mean() / lad.top01.mean(); ps = lambda r: 1 - (1 - min(1, r * f)) ** 18
        s += f" P(>= ${X}K)/season {ps(rate):.1%} ({ps(lo):.1%}-{ps(hi):.1%})"
    print(s)
