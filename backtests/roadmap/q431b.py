"""Q431b: combined growth, main 2 rooms + Sun-Mon 1 room ($60 units, B 25 / 50, 18-Sunday seasons), Sun-Mon keep vs skip-main-QBs (q431.pkl). Main multiples: q412_props (pp) / q404 (ss) r_t3x4+8."""
import numpy as np, pandas as pd
q = pd.read_pickle("/home/user/q182/q431.pkl"); q = q[q.yr.isin(["2024", "2025"])]; rng = np.random.default_rng(431)
for xk, mf in (("pp", "q412_props"), ("ss", "q404")):
    m = pd.read_pickle(f"/home/user/q182/{mf}.pkl"); m = m[(m.arm == "r_t3x4+8") & m.yr.isin(["2024", "2025"])]; M = m.assign(x=m.prize / m.cost).groupby(["date", "seed"]).x.apply(np.array).to_dict()
    for arm in ("keep", "skip"):
        S = q[(q.xk == xk) & (q.arm == arm)].groupby(["date", "seed"]).m.apply(np.array).to_dict(); keys = [k for k in S if k in M]
        mm = np.array([M[k].mean() for k in keys]); ss = np.array([S[k].mean() for k in keys])
        out = f"{xk} {arm}: Sunday-seeds {len(keys)}, corr(main, Sun-Mon) {np.corrcoef(mm, ss)[0,1]:.2f}"
        for B in (25, 50):
            G, dd = [], []
            for _ in range(4000):
                b = float(B); lo = b
                for _ in range(18):
                    k = keys[rng.integers(len(keys))]; r = M[k]; n = int(min(2, len(r), b)); pay = r[rng.choice(len(r), n, replace=False)].sum() if n > 0 else 0; cost = n
                    if b - cost >= 1: pay += S[k][rng.integers(len(S[k]))]; cost += 1
                    b += pay - cost; lo = min(lo, b)
                G.append(np.log(max(b, 1e-3) / B) / 18); dd.append(lo <= B / 2)
            out += f" | B {B}: growth {np.mean(G):+.2%}/Sunday, P(-50%) {np.mean(dd):.3f}"
        print(out)
