"""T3-48 (Q93): entered 20 concentrated on fewer QBs. Base = kept-50 every other (kept[0:40:2]). Variants: top 20 of kept 50;
q1/q2/q3 = 20 lineups whose QB is among the K QBs with the highest k3-weighted share of the kept 50 (k3 order, 35% cap at 20
for non-QBs, QBs exempt); g2 = QBs of the sim's top-2 games by ptop. Pool for the variants = live 400. Real 2026 fields."""
import os, sys, pickle
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import *  # noqa

def qsel(L, k3, N, P, allow, cap=.35):
    capn = np.ceil(cap * N); used, kept = {}, []
    for j in np.argsort(-k3):
        if len(kept) >= N: break
        q = [i for i in L[j] if P[i]["pos"] == "QB"][0]
        if q not in allow: continue
        if all(used.get(i, 0) < capn for i in L[j] if P[i]["pos"] != "QB"):
            kept.append(j)
            for i in L[j]: used[i] = used.get(i, 0) + 1
    return kept
out = {}
for W in TUNE + HOLD:
    b, P, M = week(W); games = sorted({P[i]["game"] for i in M}); G = np.stack([sum(np.asarray(M[i], float) for i in M if P[i]["game"] == g) for g in games])
    ptop = np.bincount(G.argmax(0), minlength=len(games)) / G.shape[1]; top2 = {games[k] for k in np.argsort(-ptop)[:2]}
    for s in SEEDS:
        L = live(W, s, M); T = tot(L, M); k3 = T.mean(0) + 3 * T.std(0); A = act(L, P)
        kept = select(L, k3, 50); out[(W, s, 20, "base")] = grade(W, A[kept[0:40:2]]); out[(W, s, 20, "top20")] = grade(W, A[kept[:20]])
        w = {}
        for j in kept:
            q = [i for i in L[j] if P[i]["pos"] == "QB"][0]; w[q] = w.get(q, 0) + k3[j]
        rk = sorted(w, key=lambda q: -w[q])
        for K in (1, 2, 3):
            e = qsel(L, k3, 20, P, set(rk[:K])); out[(W, s, 20, f"q{K}")] = grade(W, A[e])
        allow = {i for i in M if P[i]["pos"] == "QB" and P[i]["game"] in top2}
        e = qsel(L, k3, 20, P, allow); out[(W, s, 20, "g2")] = grade(W, A[e])
    print(W, {V: round(np.mean([out[(W, s, 20, V)][0] for s in SEEDS]), 1) for V in ("base", "top20", "q1", "q2", "q3", "g2")}, flush=True)
pickle.dump(out, open(f"{C}/t348.pkl", "wb")); summary(out, ("base", "top20", "q1", "q2", "q3", "g2"), Ns=(20,))
