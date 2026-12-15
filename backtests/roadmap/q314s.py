"""Q314s: is the real season ROI just one draw from the worlds? Sample seasons (one random world per Sunday x seed) and place real live20 / t3x4+8 ROI (q304chk actual-outcome) in that distribution. argv: world pkl"""
import sys, numpy as np, pandas as pd
df = pd.read_pickle(sys.argv[1]); rng = np.random.default_rng(1)
REAL = {("2024", "live20"): (-5, 3), ("2024", "t3x4+8"): (17, 21), ("2025", "live20"): (32, 19), ("2025", "t3x4+8"): (137, 47)}
for (y, arm), g in df.groupby(["yr", "arm"]):
    M = g.pivot_table(index=["date", "seed"], columns="w", values="prize").values  # Sunday-seed x world
    S = np.array([M[np.arange(len(M)), rng.integers(M.shape[1], size=len(M))].sum() / (60 * len(M)) - 1 for _ in range(4000)])
    r = REAL.get((y, arm)); pc = "" if r is None else " | real " + " / ".join(f"{x:+d}% at pct {100*(S <= x/100).mean():.0f}" for x in r)
    print(f"{y} {arm:7} season ROI mean {S.mean():+.0%} median {np.median(S):+.0%} p10 {np.quantile(S,.1):+.0%} p90 {np.quantile(S,.9):+.0%} P(<0) {(S<0).mean():.2f}{pc}")
print("paired season diff t3x4+8 - live20 (ROI points), same world per Sunday-seed:")
RD = {"2024": (22, 18), "2025": (105, 28)}
for y, g in df.groupby("yr"):
    A = g[g.arm == "live20"].pivot_table(index=["date", "seed"], columns="w", values="prize"); Bm = g[g.arm == "t3x4+8"].pivot_table(index=["date", "seed"], columns="w", values="prize").loc[A.index]
    A, Bm = A.values, Bm.values; n = len(A); out = []
    for _ in range(4000):
        k = rng.integers(A.shape[1], size=n); out.append((Bm[np.arange(n), k].sum() - A[np.arange(n), k].sum()) / (60 * n))
    out = np.array(out) * 100
    print(y, f"mean {out.mean():+.0f} median {np.median(out):+.0f} P(t3x4+8 ahead) {(out > 0).mean():.2f}", " | real", " / ".join(f"{x:+d} at pct {100*(out <= x).mean():.0f}" for x in RD[y]))
