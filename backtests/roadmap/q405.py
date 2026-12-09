"""Q405: final deployment table, main + Sun-Mon $3 20-max rooms (t3x4+8 rank order). Means: ss (main q404 seeds 7/11/13, Sun-Mon q405_sm seeds 7/11/13) or props (main q412_props seed 7, Sun-Mon q400 pp seed 7). Sunday = one (date, seed); rooms without replacement. B in $60 units; 18-Sunday seasons; mean log growth, median, p10 final, P(ever -50%); plus season ROI with 90% CI."""
import sys, itertools, numpy as np, pandas as pd
MODE = sys.argv[1]; rng = np.random.default_rng(405)
if MODE == "ss":
    m = pd.read_pickle("/home/user/q182/q404.pkl"); m = m[(m.arm == "r_t3x4+8") & m.seed.isin([7, 11, 13])]
    s = pd.read_pickle("/home/user/q182/q405_sm.pkl"); s = s[(s.arm == "r_t3x4+8") & (s.kind == "sunmon")]
else:
    m = pd.read_pickle("/home/user/q182/q412_props.pkl"); m = m[(m.arm == "r_t3x4+8")]
    s = pd.read_pickle("/home/user/q182/q400.pkl"); s = s[(s.arm == "pp") & (s.plan == "t3x4+8") & (s.kind == "sunmon")]
m = m[m.yr.isin(["2024", "2025"])]; s = s[s.yr.isin(["2024", "2025"])]
M = m.assign(x=m.prize / m.cost).groupby(["date", "seed"]).x.apply(np.array).to_dict(); S = s.assign(x=s.prize / s.cost).groupby(["date", "seed"]).x.apply(np.array).to_dict()
if MODE != "ss": S = {(dt, sd): v for (dt, _), v in S.items() for sd in (7, 11, 13, 17, 19)}
keys = sorted(M)
print(f"{MODE}: Sunday-seeds {len(keys)} (with Sun-Mon {sum(k in S for k in keys)}); main room mean {m.prize.sum()/m.cost.sum():.2f}, Sun-Mon {s.prize.sum()/s.cost.sum():.2f}")
def sim(B, km, ks, n=3000):
    G, dd, fin, roi = [], [], [], []
    for _ in range(n):
        b = float(B); lo = b; P_ = C_ = 0.0
        for _ in range(18):
            k = keys[rng.integers(len(keys))]; pay = cost = 0.0
            for D, kk in ((M, km), (S, ks)):
                r = D.get(k)
                if r is None or kk == 0: continue
                kk = int(min(kk, len(r), b - cost))
                if kk <= 0: continue
                pay += r[rng.choice(len(r), kk, replace=False)].sum(); cost += kk
            b += pay - cost; lo = min(lo, b); P_ += pay; C_ += cost
        G.append(np.log(max(b, 1e-3) / B) / 18); dd.append(lo <= B / 2); fin.append(b / B); roi.append(P_ / max(C_, 1) - 1)
    return np.mean(G), np.quantile(fin, .1), np.mean(dd), np.median(roi), np.quantile(roi, [.05, .95])
for B in (25, 50, 100):
    for km, ks in [(1, 0), (2, 0), (3, 0), (5, 0), (1, 1), (2, 1), (3, 1), (5, 1)]:
        g, p10, d50, mr, ci = sim(B, km, ks)
        print(f"B {B:3d} main {km} + Sun-Mon {ks}: growth {g:+.2%}/Sunday, p10 final x{p10:.2f}, P(-50%) {d50:.2f}, season ROI median {mr:+.0%} [{ci[0]:+.0%}..{ci[1]:+.0%}]")
