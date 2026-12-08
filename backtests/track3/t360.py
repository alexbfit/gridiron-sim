"""T3-60: (a) Q130 k3 on the draws where the whole slate scores in its top 30% (slate = sum of all player draws);
(b) T3-59 follow-up: reserve 10% / 20% of n for the best-k3 double bring-back lineups (2+ opponent skill players) in the live
400; (c) Q131 control: every-other-of-50 vs 200 random 20-subsets of the kept 50 (percentile of every-other's gap).
Seeds 7/11/13, real 2026 fields."""
import os, sys, pickle
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import *  # noqa
out = {}; pc = []; bbw = []
for W in TUNE + HOLD:
    b, P, M = week(W); S = sum(np.asarray(M[i], float) for i in M); hi = S >= np.quantile(S, .7)
    for s in SEEDS:
        L = live(W, s, M); T = tot(L, M); k3 = T.mean(0) + 3 * T.std(0); A = act(L, P); Th = T[hi]; k3h = Th.mean(0) + 3 * Th.std(0)
        bb = np.array([sum(P[i]["team"] == P[next(q for q in c if P[q]["pos"] == "QB")]["opp"] and P[i]["pos"] != "DST" for i in c) >= 2 for c in L])
        bbw.append((W, s, int(bb.sum())))
        for N in (150, 50):
            arms = {"c35": select(L, k3, N), "slate30": select(L, k3h, N)}
            E = [L[j] for j in np.nonzero(bb)[0]]; kE = k3[bb]
            for r in (.1, .2):
                kk = reserved(L, k3, E, kE, N, r); idx = {c: j for j, c in enumerate(L)}; arms[f"bb{int(r*100)}"] = [idx[c] for c in kk]
            for V, kept in arms.items():
                out[(W, s, N, V)] = grade(W, A[kept])
                if N == 50: out[(W, s, 20, V)] = grade(W, A[kept[0:40:2]])
            if N == 50:
                kept = np.array(arms["c35"]); eo = A[kept[0:40:2]].max(); rng = np.random.default_rng(W * 100 + s)
                rnd = np.array([A[rng.choice(kept, 20, replace=False)].max() for _ in range(200)]); pc.append((rnd < eo).mean() + .5 * (rnd == eo).mean())
pickle.dump(out, open(f"{C}/t360.pkl", "wb")); summary(out, ("c35", "slate30", "bb10", "bb20"), Ns=(150, 50, 20))
print("double bring-back lineups in the live 400 per week-seed:", bbw)
print(f"Q131: every-other-of-50 best-score percentile among random 20-subsets: mean {np.mean(pc):.2f}, per week-seed {np.round(pc, 2).tolist()}")
