"""Q407: pre-set live review rule. Deployment = every $3 20-max room on main, Early, Sun-Mon (t3x4+8, rank order). Sunday-resampled realized ROI after N Sundays under (a) the lab edge (q310 seeds 7+11, 2024-25) and (b) a no-edge world (every room multiple scaled so the mean is .87, DK's ~13% rake). Threshold = the lab-edge 10th percentile; report its power vs no edge."""
import numpy as np, pandas as pd
df = pd.concat([pd.read_pickle(f"/home/user/q182/q310_s{s}.pkl") for s in (7, 11)]); r = df[(df.arm == "r_t3x4+8") & df.yr.isin(["2024", "2025"]) & (df.kind != "afternoon")].copy(); r["m"] = r.prize / r.cost
r["key"] = r.date + "_" + r.seed.astype(str); S = r.groupby("key").agg(p=("m", "sum"), c=("m", "size"))  # one Sunday = all rooms of all kinds on that date for one seed
mu = r.m.mean(); rng = np.random.default_rng(407)
print(f"Sundays {len(S)}, rooms per Sunday {S.c.mean():.1f}, lab room mean {mu:.2f}")
for N in (4, 8, 16, 32):
    out = {}
    for nm, sc in (("lab", 1.0), ("half", (1 + (mu - 1) / 2) / mu), ("none", .87 / mu)):
        ix = rng.integers(len(S), size=(20000, N)); roi = (S.p.values[ix].sum(1) * sc) / S.c.values[ix].sum(1) - 1; out[nm] = roi
    th = np.quantile(out["lab"], .10)
    print(f"N {N:2d}: lab median {np.median(out['lab']):+.0%} p10 {th:+.0%} | half-edge median {np.median(out['half']):+.0%} | no-edge median {np.median(out['none']):+.0%}; P(no-edge ROI < lab p10) = {np.mean(out['none'] < th):.2f}, P(half-edge < lab p10) = {np.mean(out['half'] < th):.2f}")
