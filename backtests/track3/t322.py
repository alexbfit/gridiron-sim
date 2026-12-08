"""T3-22 (queue Q43, from the T3-21 audit: 85% of our stacks hold the QB's #1 projected pass-catcher vs 69% of real
top-0.1% and 57% of the field). Extras = MILP optimum per sim draw (builder rules) with the QB's #1 pass-catcher banned
from his lineup (for every QB q: x_q + x_top1(q) <= 1). 15% / 30% of n reserved, rest live 400 by k3, joint 35% cap."""
import os, sys, pickle, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import *  # noqa
import milp3
VS = ("c35", "no1_15", "no1_30"); out = {}
for W in TUNE + HOLD:
    b, P, M = week(W); S = milp3.setup(P, M); X, ids, pos, team = S["X"], S["ids"], S["pos"], S["team"]; n = S["n"]
    extra = []
    for q in np.nonzero(pos == "QB")[0]:
        pc = [k for k in range(n) if team[k] == team[q] and pos[k] in ("WR", "TE")]
        if not pc: continue
        t1 = max(pc, key=lambda k: P[ids[k]]["proj"]); extra.append(((np.arange(n) == q).astype(float) + (np.arange(n) == t1), -np.inf, 1))
    for s in SEEDS:
        t0 = time.time(); off = {7: 0, 11: 400, 13: 800}[s]
        L = live(W, s, M); TL = tot(L, M); kL = TL.mean(0) + 3 * TL.std(0)
        E = set()
        for d in range(off, off + 400):
            r = milp3.solve(S, X[d], extra)
            if r: E.add(tuple(ids[k] for k in r))
        E = list(E); TE = tot(E, M); kE = TE.mean(0) + 3 * TE.std(0)
        for N in (150, 50):
            out[(W, s, N, "c35")] = grade(W, act([L[j] for j in select(L, kL, N)], P))
            for rr in (15, 30): out[(W, s, N, f"no1_{rr}")] = grade(W, act(reserved(L, kL, E, kE, N, rr / 100), P))
        print(W, s, {V: round(out[(W, s, 150, V)][0], 1) for V in VS}, f"{time.time()-t0:.0f}s", flush=True)
pickle.dump(out, open(f"{C}/t322.pkl", "wb")); summary(out, VS)
