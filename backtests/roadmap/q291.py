"""Q291: Q220 redone per plan (live20 = top20 vs t3x4+8) from q278.pkl (seeds 7-19 averaged per room).
Old: Q220 (roadmap, bankroll): how many $3 20-max rooms per Sunday for the same 20? Real 2024-25 boards (q145.pkl live 20, seeds averaged).
Per Sunday: the $3 20-max rooms' return multiples (prize / $60). k rooms = the big Play-Action + (k-1) others drawn from that Sunday's
other $3 20-max rooms (with replacement if fewer). Bankroll B in $60 units. Log growth per Sunday and P(bankroll <= 50% at any point over
18 Sundays) by bootstrap of Sundays."""
import numpy as np, pandas as pd
import sys
ARM = sys.argv[1]; d = pd.read_pickle("/home/user/q182/q278.pkl"); d = d[d.arm == ARM]
r = d.groupby(["date", "cid"]).agg(mult=("prize", "mean"), NF=("NF", "first")).reset_index(); r["mult"] /= 60
S = {dt: (g.sort_values("NF").mult.values) for dt, g in r.groupby("date")}  # largest room last
print(f"Sundays {len(S)}, rooms per Sunday median {np.median([len(v) for v in S.values()]):.0f}; room multiple mean {r.mult.mean():.3f}, median {r.mult.median():.3f}, p90 {r.mult.quantile(.9):.2f}, max {r.mult.max():.1f}")
rng = np.random.default_rng(3); dates = list(S)
def sunday(dt, k):
    v = S[dt]; big = v[-1]; rest = v[:-1] if len(v) > 1 else v
    return (big + rng.choice(rest, k - 1).sum()) / k if k > 1 else big
print(f"\n{'B units':>8} " + " ".join(f"   k={k} g / P(-50%)" for k in range(1, 7)))
for B in (25, 50, 100, 250, 500):
    row = []
    for k in range(1, 7):
        g, dd = [], 0
        for _ in range(3000):
            w = 1.0; lo = 1.0
            for dt in rng.choice(dates, 18):
                m = sunday(dt, k); w = max(w + k * (m - 1) / B * 1.0 * (1 if w > 0 else 0) * 1, 1e-9) if False else w + k * (m - 1) / B
                lo = min(lo, w)
                if w <= 0: break
            g.append(np.log(max(w, 1e-6)) / 18); dd += lo <= .5
        row.append(f"{np.mean(g) * 100:+6.2f}% / {dd / 3000:.2f}")
    print(f"{B:8} " + " ".join(f"{x:>18}" for x in row))
