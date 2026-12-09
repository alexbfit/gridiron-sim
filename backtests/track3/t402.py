"""T3-102 (Q207 follow-up): the live blend under-projects mid/high WRs (wk 3-13: -1.2 / -1.0) and over-projects high RBs (+1.1).
Fit a per position x salary-tier additive shift on weeks 3-8 (actual - pool proj), apply it to the live matrix draws on weeks
9-13 (held out), re-rank the live 400 by k3 + 35%. Gap to optimum, top-5, top-0.1% hits."""
import os, sys, numpy as np, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import *  # noqa
from milp3 import setup, solve
def tier(p): return "hi" if p["salary"] >= 7000 else "mid" if p["salary"] >= 5000 else "lo"
res = collections.defaultdict(list)
for W in range(3, 9):
    b, P, M = week(W)
    for i in M:
        p = P[i]
        if p.get("act") is None or p["pos"] not in ("QB", "RB", "WR", "TE") or (p.get("proj") or 0) < 5: continue
        res[(p["pos"], tier(p))].append(p["act"] - p["proj"])
SH = {k: float(np.mean(v)) * len(v) / (len(v) + 30) for k, v in res.items()}   # shrunk toward 0
print({k: round(v, 2) for k, v in SH.items()})
out = {}
for W in range(9, 14):
    b, P, M = week(W); S = setup(P, M, 0, 0); av = np.array([P[i]["act"] or 0 for i in S["ids"]]); opt = av[list(solve(S, av))].sum()
    Mf = {i: (np.asarray(x, np.float32) + SH.get((P[i]["pos"], tier(P[i])), 0.0)) for i, x in M.items()}
    Mw = {i: (np.asarray(x, np.float32) + (SH.get((P[i]["pos"], tier(P[i])), 0.0) if P[i]["pos"] == "WR" else 0)) for i, x in M.items()}
    for s in SEEDS:
        try: L = live(W, s, M)
        except FileNotFoundError: continue
        A = act(L, P)
        for V, MM in (("live", M), ("all", Mf), ("wr", Mw)):
            T = tot(L, MM); k3 = T.mean(0) + 3 * T.std(0)
            for N in (150, 50):
                kept = select(L, k3, N)
                for n_, x in ({N: A[kept]} if N == 150 else {50: A[kept], 20: A[kept[0:40:2]]}).items():
                    out[(W, s, n_, V)] = (x.max() - opt, float(np.sort(x)[-5:].mean()), int((x >= BARS[W]["top01"]).sum()) if W in BARS else -1)
for N in (150, 50, 20):
    for V in ("all", "wr"):
        ks = [(W, s) for (W, s, n_, v) in out if n_ == N and v == "live"]; r = []
        for k, nm in ((0, "gap"), (1, "top5")):
            d = np.array([out[(W, s, N, V)][k] - out[(W, s, N, "live")][k] for W, s in ks]); r.append(f"{nm} {d.mean():+.2f} t {d.mean()/(d.std(ddof=1)/np.sqrt(len(d))+1e-9):+.1f}")
        kb = [(W, s) for W, s in ks if out[(W, s, N, V)][2] >= 0]
        r.append(f"top.1% {sum(out[(W, s, N, V)][2] for W, s in kb)} vs {sum(out[(W, s, N, 'live')][2] for W, s in kb)}")
        print(f"hold wk9-13 n {N} {V:3}: " + " | ".join(r) + f" (n {len(ks)})")
