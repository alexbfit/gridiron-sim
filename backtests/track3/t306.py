"""T3-06 (queue Q11): reserved share of lighter stacks. Extras = MILP optimum per sim draw (400 draws per week-seed as
T3-02) with  s1b1 : QB + 1 own WR/TE + 1 bring-back,  s2b0 : QB + 2 own, no bring-back required; other rules as builder.
Reserve 15% / 30% of n for the extras (k3), the rest live 400 by k3, joint 35% cap."""
import os, sys, pickle, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import *  # noqa
import milp3
VS = ("c35", "s1b1_15", "s1b1_30", "s2b0_15", "s2b0_30"); out = {}
for W in TUNE + HOLD:
    b, P, M = week(W); SS = {"s1b1": milp3.setup(P, M, 1, 1), "s2b0": milp3.setup(P, M, 2, 0)}
    for s in SEEDS:
        t0 = time.time(); off = {7: 0, 11: 400, 13: 800}[s]
        L = live(W, s, M); TL = tot(L, M); kL = TL.mean(0) + 3 * TL.std(0)
        for N in (150, 50): out[(W, s, N, "c35")] = grade(W, act([L[j] for j in select(L, kL, N)], P))
        for tag, S in SS.items():
            E = set()
            for d in range(off, off + 400):
                r = milp3.solve(S, S["X"][d])
                if r: E.add(tuple(S["ids"][k] for k in r))
            E = list(E); TE = tot(E, M); kE = TE.mean(0) + 3 * TE.std(0)
            for N in (150, 50):
                for rr in (15, 30): out[(W, s, N, f"{tag}_{rr}")] = grade(W, act(reserved(L, kL, E, kE, N, rr / 100), P))
        print(W, s, {V: round(out[(W, s, 150, V)][0], 1) for V in VS}, f"{time.time()-t0:.0f}s", flush=True)
pickle.dump(out, open(f"{C}/t306.pkl", "wb")); summary(out, VS)
