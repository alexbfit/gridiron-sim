"""Q459: Q424 review lines re-set from the 3-draw props labs (q449.pkl): lab 5th percentile of the N-Sunday mean field percentile (N 4/8/16/32) for main rooms, Sun-Mon rooms and all rooms (3 main + 1 SM per Sunday); power vs a true-50 world (shift null) and a half-edge world."""
import os, numpy as np, pandas as pd
df = pd.read_pickle(os.environ.get("IN", "/home/user/q182/q449.pkl")); df = df[(df.plan == "t3x4+8") & df.yr.isin(["2024", "2025"])]; rng = np.random.default_rng(459)
U = {k: [h.mp.values for _, h in df[df.kind == k].groupby(["date", "seed", "draw"])] for k in ("main", "sunmon")}
E = {k: df[df.kind == k].mp.mean() - .5 for k in U}
def sunday(k, n):  # n rooms (without replacement), returns (sum pct, count)
    v = U[k][rng.integers(len(U[k]))]; n = min(n, len(v)); return v[rng.choice(len(v), n, replace=False)].sum(), n
for name, plan in (("main x3", {"main": 3}), ("Sun-Mon x1", {"sunmon": 1}), ("all (3 main + SM)", {"main": 3, "sunmon": 1})):
    out = f"{name}: "
    for N in (4, 8, 16, 32):
        R = {w: [] for w in ("lab", "half", "none")}
        for _ in range(8000):
            s = c = 0.; sh = {"lab": 0., "half": 0., "none": 0.}
            for _ in range(N):
                for k, n in plan.items():
                    a, b = sunday(k, n); s += a; c += b
                    for w, f in (("half", .5), ("none", 1.)): sh[w] += f * E[k] * b
            for w in R: R[w].append((s - sh[w]) / c)
        th = np.quantile(R["lab"], .05); out += f"N{N}: line {th:.3f} (lab median {np.median(R['lab']):.3f}) power true-50 {np.mean(np.array(R['none']) < th):.2f}, half {np.mean(np.array(R['half']) < th):.2f} | "
    print(out)
