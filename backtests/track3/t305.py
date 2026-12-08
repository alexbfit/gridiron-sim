"""T3-05 (queue Q15 + Q18, from the T3-04 audit: real top-0.1% lineups pair DST + own RB 24% vs field 19% vs ours 11%;
they hold one of the 2 highest-owned RBs 60% vs ours 47%). Extras: MILP optimum per sim draw (builder rules) with
 dstrb : every lineup's DST has an own-team RB
 chalk : at least one of the 2 highest projected-owned RBs
400 draws per (week, seed) as T3-02. Reserved share r of n (15% / 30%) goes to the extras best by k3; the rest from the
live 400 by k3; one joint 35% cap. c35 = baseline."""
import os, sys, pickle, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import *  # noqa
import milp3
def reserved(L, kL, E, kE, N, r, cap=.35):
    capn = np.ceil(cap * N); used, kept = {}, []; nE = int(round(r * N))
    for cands, sc, lim in ((E, kE, nE), (L, kL, N)):
        for j in np.argsort(-sc):
            if len(kept) >= lim: break
            c = cands[j]
            if c in kept: continue
            if all(used.get(i, 0) < capn for i in c):
                kept.append(c)
                for i in c: used[i] = used.get(i, 0) + 1
    return kept
VS = ("c35", "dstrb15", "dstrb30", "chalk15", "chalk30"); out = {}
for W in TUNE + HOLD:
    b, P, M = week(W); S = milp3.setup(P, M); X, ids, pos, team = S["X"], S["ids"], S["pos"], S["team"]
    ex = {}
    rows = []
    for d in np.nonzero(pos == "DST")[0]: rows.append(((pos == "RB") & (team == team[d])).astype(float) - 1.0 * (np.arange(S["n"]) == d))
    ex["dstrb"] = [(r, 0, np.inf) for r in rows]
    rb = [k for k in np.argsort(-np.array([P[i]["own"] for i in ids])) if pos[k] == "RB"][:2]
    ex["chalk"] = [(np.isin(np.arange(S["n"]), rb).astype(float), 1, np.inf)]
    for s in SEEDS:
        t0 = time.time(); off = {7: 0, 11: 400, 13: 800}[s]
        L = live(W, s, M); TL = tot(L, M); kL = TL.mean(0) + 3 * TL.std(0)
        for N in (150, 50): out[(W, s, N, "c35")] = grade(W, act([L[j] for j in select(L, kL, N)], P))
        for tag, extra in ex.items():
            E = set()
            for d in range(off, off + 400):
                r = milp3.solve(S, X[d], extra)
                if r: E.add(tuple(ids[k] for k in r))
            E = list(E); TE = tot(E, M); kE = TE.mean(0) + 3 * TE.std(0)
            for N in (150, 50):
                for rr in (15, 30): out[(W, s, N, f"{tag}{rr}")] = grade(W, act(reserved(L, kL, E, kE, N, rr / 100), P))
        print(W, s, {V: round(out[(W, s, 150, V)][0], 1) for V in VS}, f"{time.time()-t0:.0f}s", flush=True)
pickle.dump(out, open(f"{C}/t305.pkl", "wb")); summary(out, VS)
