"""T3-26: climbed lineups as a reserved share (aimed at n 50). Pools from T3-18's cache (live 400 L and climbed-on-A set
H per week-seed). r% of n from climbed lineups (best k3 on all 2,000), the rest from the live 400 by k3, joint 35% cap.
r = 10 / 20 / 30 / 50%, vs c35 and plain H (no reservation)."""
import os, sys, pickle
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import *  # noqa
PO = pickle.load(open(f"{C}/t318_pools.pkl", "rb")); out = {}; VS = ("c35", "H", "r10", "r20", "r30", "r50")
for W in TUNE + HOLD:
    b, P, M = week(W)
    for s in SEEDS:
        L, H = PO[(W, s)]["L"], PO[(W, s)]["H"]; Ls = set(L); E = [c for c in H if c not in Ls]
        k = lambda Z: (lambda TT: TT.mean(0) + 3 * TT.std(0))(tot(Z, M)); kL, kH, kE = k(L), k(H), k(E)
        for N in (150, 50):
            out[(W, s, N, "c35")] = grade(W, act([L[j] for j in select(L, kL, N)], P)); out[(W, s, N, "H")] = grade(W, act([H[j] for j in select(H, kH, N)], P))
            for r in (10, 20, 30, 50): out[(W, s, N, f"r{r}")] = grade(W, act(reserved(L, kL, E, kE, N, r / 100), P))
    print(W, flush=True)
pickle.dump(out, open(f"{C}/t326.pkl", "wb")); summary(out, VS)
