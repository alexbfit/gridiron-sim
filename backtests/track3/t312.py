"""T3-12: do more sim draws in the final sort help? Proxy in the lab (one 2,000-draw matrix): k3 on 500 / 1,000 draws
(4 / 2 disjoint blocks, averaged) vs on all 2,000. If 1,000 is clearly worse than 2,000, going from 2,000 to 10,000 live
is likely to help too. Live 400, 35% cap, seeds 7/11/13."""
import os, sys, pickle
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import *  # noqa
out = {}
for W in TUNE + HOLD:
    b, P, M = week(W)
    for s in SEEDS:
        L = live(W, s, M); T = tot(L, M); A = act(L, P)
        for N in (150, 50):
            for nd in (250, 500, 1000, 2000):
                g = [grade(W, A[select(L, T[a:a + nd].mean(0) + 3 * T[a:a + nd].std(0), N)]) for a in range(0, 2000, nd)]
                out[(W, s, N, f"d{nd}")] = (np.mean([x[0] for x in g]), np.mean([x[1] for x in g]), np.mean([x[2] for x in g]))
    print(W, flush=True)
pickle.dump(out, open(f"{C}/t312.pkl", "wb")); summary(out, ("d250", "d500", "d1000", "d2000"))
