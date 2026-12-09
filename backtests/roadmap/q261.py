"""Q261: robustness of the Q241 top-4 x5 lead. Data: q241d.pkl (2024-25 lab, 5 seeds, every real $3 20-max room per slate) and q241e.pkl (2026 live pools, 3 seeds).
Checks: per seed; leave-one-Sunday-out; room-size splits; two-room structure (largest $3 20-max room = "big PA" + one small room); bootstrap P(top4 loses over 18 Sundays)."""
import pandas as pd, numpy as np
a = pd.read_pickle("/home/user/q182/q241d.pkl"); a["yr"] = a.date.str[:4]; a = a.rename(columns={"NF": "N"})
b = pd.read_pickle("/home/user/q182/q241e.pkl"); b["yr"] = "2026"; b["date"] = "W" + b.W.astype(str)
D = pd.concat([a[["yr", "date", "cid", "seed", "arm", "N", "prize", "cost"]], b[["yr", "date", "cid", "seed", "arm", "N", "prize", "cost"]]])
D = D[D.arm.isin(["top4", "top20"])]; D["net"] = D.prize - D.cost
roi = lambda g: g.prize.sum() / g.cost.sum() - 1
print("== per seed ROI top4 vs top20 (live)")
for (y, s), g in D.groupby(["yr", "seed"]): print(f"{y} seed {s:2}: top4 {roi(g[g.arm=='top4']):+.0%}  live {roi(g[g.arm=='top20']):+.0%}  ({g.date.nunique()} Sundays)")
print("\n== leave-one-Sunday-out: min / max of (top4 ROI - live ROI) and how many drops flip the sign")
for y, g in D.groupby("yr"):
    ds = g.date.unique(); diffs = [roi(g[(g.arm == "top4") & (g.date != d)]) - roi(g[(g.arm == "top20") & (g.date != d)]) for d in ds]
    print(f"{y}: full {roi(g[g.arm=='top4'])-roi(g[g.arm=='top20']):+.0%}, LOSO min {min(diffs):+.0%} max {max(diffs):+.0%}, flips {sum(x < 0 for x in diffs)}/{len(ds)}")
print("\n== by room size")
D["sz"] = pd.cut(D.N, [0, 2000, 5000, 20000, 1e7], labels=["<2K", "2-5K", "5-20K", "20K+"])
for (y, sz), g in D.groupby(["yr", "sz"], observed=True): print(f"{y} {sz:6} rooms {g.cid.nunique():3}: top4 {roi(g[g.arm=='top4']):+.0%}  live {roi(g[g.arm=='top20']):+.0%}")
print("\n== two-room structure per Sunday x seed: big = largest $3 20-max room, small = median-size other room")
rows = []
for (y, d, s), g in D.groupby(["yr", "date", "seed"]):
    rooms = g.drop_duplicates("cid").sort_values("N"); 
    if len(rooms) < 2: continue
    big = rooms.cid.iloc[-1]; small = rooms.cid.iloc[(len(rooms) - 1) // 2]
    v = lambda cid, arm: g[(g.cid == cid) & (g.arm == arm)].net.sum()
    rows.append(dict(yr=y, date=d, seed=s, live_both=v(big, "top20") + v(small, "top20"), top4_small=v(big, "top20") + v(small, "top4"), top4_both=v(big, "top4") + v(small, "top4")))
T = pd.DataFrame(rows)
for y, g in T.groupby("yr"): print(f"{y}: net per Sunday-seed (cost $120) live_both {g.live_both.mean():+.1f}  top4_small_only {g.top4_small.mean():+.1f}  top4_both {g.top4_both.mean():+.1f}  (n {len(g)})")
print("\n== bootstrap: P(top4_both net < live_both net) over a season of 18 Sundays (resample Sunday-seed rows, pooled 2024-26)")
rng = np.random.default_rng(3); dd = (T.top4_both - T.live_both).values; ds = (T.top4_small - T.live_both).values
for nm, x in (("top4 both rooms", dd), ("top4 small room only", ds)):
    s = np.array([x[rng.integers(0, len(x), 18)].sum() for _ in range(20000)]); print(f"{nm}: mean gain per Sunday ${x.mean():+.1f}; P(lose to live over 18 Sundays) {np.mean(s < 0):.2f}")
