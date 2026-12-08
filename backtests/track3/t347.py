"""T3-47: QB-game floor on the real 2026 fields (live 400, seeds 7/11/13), f 0.8 / 1.2 / 1.6, n 150 / 50 / entered 20, paired
vs c35. ptop = share of sim draws where the game's fantasy total (all its players) is the slate's highest."""
import os, sys, pickle
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import *  # noqa
def fsel(L, k3, N, P, floor, cap=.35):
    capn = np.ceil(cap * N); used, kept, g = {}, [], {}; o = np.argsort(-k3); qg = [next(P[i]["game"] for i in c if P[i]["pos"] == "QB") for c in L]
    def fits(j): return j not in kept and all(used.get(i, 0) < capn for i in L[j])
    def add(j):
        kept.append(j); g[qg[j]] = g.get(qg[j], 0) + 1
        for i in L[j]: used[i] = used.get(i, 0) + 1
    for gm, need in sorted((floor or {}).items(), key=lambda x: -x[1]):
        for j in o:
            if g.get(gm, 0) >= need or len(kept) >= N: break
            if qg[j] == gm and fits(j): add(j)
    for j in o:
        if len(kept) >= N: break
        if fits(j): add(j)
    return kept
FS = (0, .8, 1.2, 1.6); out = {}
for W in TUNE + HOLD:
    b, P, M = week(W); games = sorted({P[i]["game"] for i in M}); G = np.stack([sum(np.asarray(M[i], float) for i in M if P[i]["game"] == g) for g in games])
    ptop = dict(zip(games, np.bincount(G.argmax(0), minlength=len(games)) / G.shape[1]))
    for s in SEEDS:
        L = live(W, s, M); T = tot(L, M); k3 = T.mean(0) + 3 * T.std(0); A = act(L, P)
        for f in FS:
            V = f"f{f}"
            for N in (150, 50):
                kept = fsel(L, k3, N, P, {g: np.ceil(p * N * f) for g, p in ptop.items()} if f else None); out[(W, s, N, V)] = grade(W, A[kept])
                if N == 50: out[(W, s, 20, V)] = grade(W, A[kept[0:40:2]])
pickle.dump(out, open(f"{C}/t347.pkl", "wb")); summary(out, tuple(f"f{f}" for f in FS), Ns=(150, 50, 20))
for N in (150, 50, 20):
    for f in FS[1:]:
        for lab, ws in (("tune", TUNE), ("hold", HOLD)):
            d = np.array([out[(W, s, N, f"f{f}")][0] - out[(W, s, N, "f0")][0] for W in ws for s in SEEDS])
            print(f"n {N} f {f} {lab}: {d.mean():+.2f} t {d.mean() / (d.std(ddof=1) / np.sqrt(len(d)) + 1e-9):+.1f} w{(d > 0).sum()}/l{(d < 0).sum()}")
