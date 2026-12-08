"""T3-25: more starting points for the climb. Starts = live 400 + T3-02's lam-0.35 MILP pool (400 per week-seed, partly
noised projections). Climb all starts on draws 0-999 (hcA protocol), sort k3 on all 2,000, 35% cap.
 hcA     live + climbed live (reference)
 hc2     live + climbed live + climbed lam-0.35 pool
 hc2raw  same, plus the un-climbed lam-0.35 pool"""
import os, sys, pickle, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import *  # noqa
from lib import rules
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "t324.py")).read().split("def kick")[0].split("from lib import rules")[1])
PO = pickle.load(open(f"{C}/t302.pkl", "rb"))["pools"]
VS = ("c35", "hcA", "hc2", "hc2raw"); out = {}
for W in TUNE + HOLD:
    b, P, M = week(W)
    ok_ids = [i for i in M if (P[i].get("status") or "").upper() not in ("O", "OUT", "IR") and P[i]["salary"] and P[i]["proj"] >= 0.5]
    bypos = {}
    for i in ok_ids: bypos.setdefault(P[i]["pos"], []).append(i)
    D = {i: np.asarray(M[i], np.float64)[:1000] for i in ok_ids}; proj = {i: np.full(1000, P[i]["proj"]) for i in P}
    for s in SEEDS:
        t0 = time.time(); L = [tuple(sorted(c)) for c in live(W, s, M)]; Ls = set(L); T = tot(L, M); k3 = T.mean(0) + 3 * T.std(0)
        R = [tuple(sorted(c)) for c in PO[(W, s, 0.35)] if tuple(sorted(c)) not in Ls]; TR = tot(R, M)
        hl = {tuple(sorted(climb(list(L[j]), T[:1000, j].copy(), D, P, bypos, proj)[0])) for j in range(len(L))}
        hr = {tuple(sorted(climb(list(R[j]), TR[:1000, j].copy(), D, P, bypos, proj)[0])) for j in range(len(R))}
        pools = {"hcA": L + [c for c in hl if c not in Ls], "hc2": L + [c for c in hl | hr if c not in Ls], "hc2raw": L + [c for c in hl | hr | set(R) if c not in Ls]}
        for N in (150, 50):
            out[(W, s, N, "c35")] = grade(W, act([L[j] for j in select(L, k3, N)], P))
            for V, U in pools.items(): TU = tot(U, M); out[(W, s, N, V)] = grade(W, act([U[j] for j in select(U, TU.mean(0) + 3 * TU.std(0), N)], P))
        print(W, s, {V: round(out[(W, s, 150, V)][0], 1) for V in VS}, {V: round(out[(W, s, 50, V)][0], 1) for V in VS}, f"{time.time()-t0:.0f}s", flush=True)
pickle.dump(out, open(f"{C}/t325.pkl", "wb")); summary(out, VS)
