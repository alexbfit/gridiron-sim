"""Q555-q4 (Q563 rows, props): same lines for the per-QB cap of 4. Q555: live review lines for each Play-Action option (g1.0 greedy 20 / k3d20 / t3x4+8), from the PA lab (q554.py frame, 24 PA slates
2024-25, 5 seeds x 3 draw sets) on props and SS means. Per Sunday: mp = mean field pct of the 20 PA entries; bp = field pct of the best
entry (top-end line). Line = lab 5th percentile of the N-Sunday mean (5% false alarm on the lab edge), N 4/8/16/32. Power: mp vs a
true-50 world (shift to .5) and half edge; bp vs a no-edge world (best of k random entries, k = distinct lineups). Also PA + Sun-Mon
(t3x4+8 Sun-Mon, ppfix props, q449f.pkl) for the all-room mean pct."""
import numpy as np, pandas as pd
rng = np.random.default_rng(555); NS = (4, 8, 16, 32); B = 6000
F = {"props": pd.read_pickle("/home/user/q182/q563.pkl").query("arm in [\"q4\", \"g1.0\", \"k3d20\"]")}
sm = pd.read_pickle("/home/user/q182/q449f.pkl"); sm = sm[(sm.plan == "t3x4+8") & (sm.kind == "sunmon") & sm.yr.isin(["2024", "2025"])]
SM = sm.mp.values; Esm = SM.mean() - .5
K = {"g1.0": 20, "k3d20": 20, "t3x4+8": 11, "q4": 20}
def lines(v, null=None, shift=None):
    out = []
    for N in NS:
        S = v[rng.integers(len(v), size=(B, N))].mean(1); th = np.quantile(S, .05)
        pw = ""
        if shift is not None:
            pw = f" pow50 {np.mean(S - shift < th):.2f} half {np.mean(S - shift / 2 < th):.2f}"
        if null is not None:
            Z = null(B, N); pw = f" pow-null {np.mean(Z < th):.2f}"
        out.append(f"N{N} {th:.3f}{pw}")
    return f"median {np.median(v):.3f} | " + " | ".join(out)
for m, df in F.items():
    df = df[df.yr.isin(["2024", "2025"]) & (df.n >= 100000)]
    print(f"== {m} means ({df.date.nunique()} slates, {len(df) // 3} runs per arm)")
    for arm, g in df.groupby("arm"):
        mp, bp = g.mp.values, g.bp.values; k = K[arm]
        print(f"  {arm:7s} PA mean pct: {lines(mp, shift=mp.mean() - .5)}")
        nullb = lambda b, n, k=k: rng.random((b, n, k)).max(2).mean(1)
        print(f"  {arm:7s} PA best-entry pct: {lines(bp, null=nullb)}")
        # all rooms: PA 20 + Sun-Mon 20 per Sunday, equal weight
        allv = (mp[rng.integers(len(mp), size=20000)] + SM[rng.integers(len(SM), size=20000)]) / 2
        print(f"  {arm:7s} PA + Sun-Mon mean pct: {lines(allv, shift=allv.mean() - .5)}")
        print(f"  {arm:7s} lab: mean pct {mp.mean():.3f}, best pct {bp.mean():.4f} (median best rank {10 ** np.median(g.lrank) * g.n.median():.0f}), by year " +
              ", ".join(f"{y} {h.mp.mean():.3f}/{h.bp.mean():.4f}" for y, h in g.groupby("yr")))
