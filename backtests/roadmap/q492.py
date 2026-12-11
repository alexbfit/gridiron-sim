"""Q492/Q493: with one main room, big $3 PA (100K+) or a small $3 20-max room (<20K)? And Sun-Mon alone (no main room). Main props t3x4+8 on 3 seeds x 3 draws (q492.pkl from q443 with board size n);
Sun-Mon ppfix t3x4+8 from q490s.pkl. Sizing as q490z: B in $60 units, 18 Sundays, 20k seasons, worlds lab/half/none (multiplier shrunk toward .87)."""
import numpy as np, pandas as pd
rng = np.random.default_rng(492)
m = pd.read_pickle("/home/user/q182/q492.pkl"); m = m[(m.plan == "t3x4+8") & m.yr.isin(["2024", "2025"])]; m["m"] = m.prize / m.cost
m["sz"] = np.where(m.n >= 100000, "big", np.where(m.n < 20000, "small", "mid"))
print(m.groupby(["sz", "yr"]).agg(rooms=("m", "size"), mult=("m", "mean"), pct=("mp", "mean")).round(3))
def wob(g):
    t = g.groupby("date").agg(p=("prize", "sum"), c=("cost", "sum")); return t.p.sum() / t.c.sum() - 1, (t.p.sum() - t.p.max()) / (t.c.sum() - t.c[t.p.idxmax()]) - 1
for sz, g in m.groupby("sz"):
    print(sz, " ".join(f"{dn} {wob(h)[0]:+.0%} ({wob(h)[1]:+.0%})" for dn, h in g.groupby("draw")), f"| pooled {wob(g)[0]:+.0%} ({wob(g)[1]:+.0%}) median room mult {g.m.median():.2f} P(room>=1) {(g.m >= 1).mean():.2f}")
# per Sunday (date, seed, draw): one big room (largest) and one random small room
S = {}
for k, h in m.groupby(["date", "seed", "draw"]):
    b = h[h.sz == "big"]; s = h[h.sz == "small"]
    S[k] = (b.sort_values("n").m.values[-1] if len(b) else np.nan, s.m.values if len(s) else None)
both = [v for v in S.values() if not np.isnan(v[0]) and v[1] is not None]
print(f"Sundays with both a big and a small room: {len(both)} of {len(S)}; big mult {np.mean([v[0] for v in both]):.2f}, small mult {np.mean([v[1].mean() for v in both]):.2f}")
j = pd.read_pickle("/home/user/q182/q490s.pkl"); j = j[j.yr.isin(["2024", "2025"]) & (j.room == "sunmon")]; SM = (j.prize / j.cost).values
MU = dict(big=np.mean([v[0] for v in both]), small=np.mean([v[1].mean() for v in both]), sm=SM.mean())
def season(world, plan, B):
    w = {"lab": 1, "half": .5, "none": 0}[world]; sc = lambda mu: 1 + (.87 / mu - 1) * (1 - w); b = float(B); lo = b
    for t in range(18):
        bg, sm_ = both[rng.integers(len(both))]
        if plan in ("big", "small") and b >= 1: b += (bg * sc(MU["big"]) if plan == "big" else rng.choice(sm_) * sc(MU["small"])) - 1
        if b >= 1: b += SM[rng.integers(len(SM))] * sc(MU["sm"]) - 1
        lo = min(lo, b)
    return np.log(max(b, 1e-3) / B) / 18, lo <= B / 2, b < B
for B in (25,):
    for world in ("lab", "half", "none"):
        for plan in ("big", "small", "smonly"):
            r = np.array([season(world, plan, B) for _ in range(20000)])
            print(f"B {B} {world:4s} {plan:6s}+SM: growth/Sunday {np.mean(r[:,0])*100:+.2f}%  median {np.median(r[:,0])*100:+.2f}%  P(-50%) {r[:,1].mean():.3f}  P(end<start) {r[:,2].mean():.3f}")
