"""T3-10: ownership as a tie-break only (Alex's 12/7 rule: highest ceiling first, ownership only to break ties). T3-09 found
the live 400's k3 is nearly flat at the top (two 1,000-draw halves pick only 64% / 41% of the same 150 / 50), so a small
ownership term mostly reorders near-ties. score = k3 - lam x sum of projected ownership (%), lam 0.05 / 0.1 / 0.2;
and lp = k3 - mu x (-sum log own) (product ownership), mu 0.5 / 1. 35% cap, live 400, seeds 7/11/13."""
import os, sys, pickle
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import *  # noqa
VS = ("c35", "o0.05", "o0.1", "o0.2", "lp0.5", "lp1"); out = {}
for W in TUNE + HOLD:
    b, P, M = week(W)
    for s in SEEDS:
        L = live(W, s, M); T = tot(L, M); k3 = T.mean(0) + 3 * T.std(0); A = act(L, P)
        own = np.array([sum(P[i]["own"] for i in c) for c in L]); lo = np.array([sum(np.log(max(P[i]["own"], .1)) for i in c) for c in L])
        sc = {"c35": k3, "o0.05": k3 - .05 * own, "o0.1": k3 - .1 * own, "o0.2": k3 - .2 * own, "lp0.5": k3 - .5 * lo, "lp1": k3 - 1.0 * lo}
        for N in (150, 50):
            for V in VS: out[(W, s, N, V)] = grade(W, A[select(L, sc[V], N)])
    print(W, {V: round(np.mean([out[(W, s, 150, V)][0] for s in SEEDS]), 1) for V in VS}, flush=True)
pickle.dump(out, open(f"{C}/t310.pkl", "wb")); summary(out, VS)
