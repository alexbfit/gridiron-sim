"""T3-02: "optimizer randomness" pool. Candidate = MILP optimum (builder rules) of mean + lam * (draw - mean), i.e. a
partly noised projection, like the randomness slider pros use. 400 draws per (week, seed): seed 7 = draws 0-399,
11 = 400-799, 13 = 800-1199. lam 0.35 / 0.6 / 1.0 (1.0 = R53's per-draw optimum). Selection k3 + 35% on the full matrix.
Also u<lam> = live 400 + that pool, k3 + 35%."""
import os, sys, pickle, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import *  # noqa
import milp3
LAMS = (0.35, 0.6, 1.0); VS = ("c35",) + tuple(f"m{l}" for l in LAMS) + tuple(f"u{l}" for l in LAMS); out = {}; pools = {}
for W in TUNE + HOLD:
    b, P, M = week(W); S = milp3.setup(P, M); X = S["X"]; mu = X.mean(0); ids = S["ids"]
    for s in SEEDS:
        t0 = time.time(); off = {7: 0, 11: 400, 13: 800}[s]
        L = live(W, s, M); TL = tot(L, M); k3L = TL.mean(0) + 3 * TL.std(0); AL = act(L, P)
        res = {"c35": (L, k3L, AL)}
        for lam in LAMS:
            pool = set()
            for d in range(off, off + 400):
                r = milp3.solve(S, mu + lam * (X[d] - mu))
                if r: pool.add(tuple(ids[k] for k in r))
            pool = list(pool); pools[(W, s, lam)] = pool; T = tot(pool, M); k3 = T.mean(0) + 3 * T.std(0); A = act(pool, P)
            res[f"m{lam}"] = (pool, k3, A)
            U = L + [c for c in pool if c not in set(L)]; TU = tot(U, M); res[f"u{lam}"] = (U, TU.mean(0) + 3 * TU.std(0), act(U, P))
        for N in (150, 50):
            for V, (cands, sc, AA) in res.items(): out[(W, s, N, V)] = grade(W, AA[select(cands, sc, N)])
        print(W, s, {l: len(pools[(W, s, l)]) for l in LAMS}, "pool best", {l: round(act(pools[(W, s, l)], P).max() - BARS[W]["first"], 1) for l in LAMS},
              {V: round(out[(W, s, 150, V)][0], 1) for V in VS}, f"{time.time()-t0:.0f}s", flush=True)
pickle.dump(dict(out=out, pools=pools), open(f"{C}/t302.pkl", "wb")); summary(out, VS)
