"""T3-07 (queue Q10): game-level leverage. Per game: ptop = share of sim draws where the game's fantasy total (all its
players) is the slate's highest; fshare = the field's projected stack share = the game's QBs' projected ownership / sum
over games. QB-game quotas for the n: lev = n x (ptop / fshare) normalised (ptop^1 x fshare^-1), ptop = n x ptop.
Selection from the live 400 by k3 + 35% cap with the per-game QB quota (ceil), then filled by k3 without quota if short.
Also lev50 = sqrt leverage (ptop / sqrt(fshare))."""
import os, sys, pickle, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import *  # noqa
def qsel(cands, sc, N, quota, P, cap=.35):
    capn = np.ceil(cap * N); used, kept, g = {}, [], collections.Counter()
    for phase in (0, 1):
        for j in np.argsort(-sc):
            if len(kept) >= N: break
            if j in kept: continue
            qg = next(P[i]["game"] for i in cands[j] if P[i]["pos"] == "QB")
            if phase == 0 and g[qg] >= np.ceil(quota.get(qg, 0)): continue
            if all(used.get(i, 0) < capn for i in cands[j]):
                kept.append(j); g[qg] += 1
                for i in cands[j]: used[i] = used.get(i, 0) + 1
    return kept
VS = ("c35", "ptop", "lev", "lev50"); out = {}
for W in TUNE + HOLD:
    b, P, M = week(W); games = sorted({P[i]["game"] for i in M})
    G = np.stack([sum(np.asarray(M[i], float) for i in M if P[i]["game"] == g) for g in games]); ptop = np.bincount(G.argmax(0), minlength=len(games)) / G.shape[1]
    qo = np.array([sum(P[i]["own"] for i in P if P[i]["pos"] == "QB" and P[i]["game"] == g) for g in games]); fs = qo / qo.sum()
    sc = {"ptop": ptop, "lev": ptop / np.maximum(fs, .01), "lev50": ptop / np.sqrt(np.maximum(fs, .01))}
    for s in SEEDS:
        L = live(W, s, M); T = tot(L, M); k3 = T.mean(0) + 3 * T.std(0); A = act(L, P)
        for N in (150, 50):
            out[(W, s, N, "c35")] = grade(W, A[select(L, k3, N)])
            for V, v in sc.items():
                q = {g: N * x / v.sum() for g, x in zip(games, v)}; out[(W, s, N, V)] = grade(W, A[qsel(L, k3, N, q, P)])
    print(W, "ptop", {g[-7:]: round(p, 2) for g, p in zip(games, ptop) if p > .08}, {V: round(np.mean([out[(W, s, 150, V)][0] for s in SEEDS]), 1) for V in VS}, flush=True)
pickle.dump(out, open(f"{C}/t307.pkl", "wb")); summary(out, VS)
