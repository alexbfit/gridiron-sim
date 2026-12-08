"""T3-57 (Q115): cap QB + pass-catcher PAIRS on top of k3 + 35%: no QB + same-team WR/TE pair in more than X% of n
(10 / 15 / 20%). Live 400, seeds 7/11/13, n 150 / 50 / entered 20, real 2026 fields."""
import os, sys, pickle
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import *  # noqa
def psel(L, k3, N, P, pc, cap=.35):
    capn = np.ceil(cap * N); pcap = max(1, np.ceil(pc * N)); used, pu, kept = {}, {}, []
    for j in np.argsort(-k3):
        if len(kept) >= N: break
        q = next(i for i in L[j] if P[i]["pos"] == "QB"); prs = [(q, i) for i in L[j] if P[i]["team"] == P[q]["team"] and P[i]["pos"] in ("WR", "TE")]
        if all(used.get(i, 0) < capn for i in L[j]) and all(pu.get(p, 0) < pcap for p in prs):
            kept.append(j)
            for i in L[j]: used[i] = used.get(i, 0) + 1
            for p in prs: pu[p] = pu.get(p, 0) + 1
    if len(kept) < N:   # fill if the pair cap starves the pool
        for j in np.argsort(-k3):
            if len(kept) >= N: break
            if j not in kept and all(used.get(i, 0) < capn for i in L[j]):
                kept.append(j)
                for i in L[j]: used[i] = used.get(i, 0) + 1
    return kept
VS = ("c35", "p10", "p15", "p20"); out = {}
for W in TUNE + HOLD:
    b, P, M = week(W)
    for s in SEEDS:
        L = live(W, s, M); T = tot(L, M); k3 = T.mean(0) + 3 * T.std(0); A = act(L, P)
        for N in (150, 50):
            for V in VS:
                kept = select(L, k3, N) if V == "c35" else psel(L, k3, N, P, int(V[1:]) / 100); out[(W, s, N, V)] = grade(W, A[kept])
                if N == 50: out[(W, s, 20, V)] = grade(W, A[kept[0:40:2]])
pickle.dump(out, open(f"{C}/t357.pkl", "wb")); summary(out, VS, Ns=(150, 50, 20))
