"""T3-34: are the climbed lineups near-duplicates? The builder's candidates obey min-uniq 4 against each other, but a climbed
lineup is 1-6 swaps from its parent, so the hcA set can hold near-copies (less breadth, which may be the n 50 harm).
Selection with a min-uniq rule among kept lineups (a new pick must differ from every kept one by >= u players), u = 2/3/4,
on the live 400 (c35u) and on live + climbed (H, T3-18 cache), k3 + 35%. Also reports the mean max-overlap in each set."""
import os, sys, pickle
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import *  # noqa
PO = pickle.load(open(f"{C}/t318_pools.pkl", "rb"))
def sel_u(cands, score, N, u, cap=.35):
    capn = np.ceil(cap * N); used, kept, sets = {}, [], []
    for j in np.argsort(-np.asarray(score)):
        if len(kept) >= N: break
        s = set(cands[j])
        if u and any(len(s - t) < u for t in sets): continue
        if all(used.get(i, 0) < capn for i in s):
            kept.append(j); sets.append(s)
            for i in s: used[i] = used.get(i, 0) + 1
    return kept
VS = ("c35", "c35u2", "c35u4", "H", "Hu2", "Hu3", "Hu4"); out = {}; ov = {}
for W in TUNE + HOLD:
    b, P, M = week(W)
    for s in SEEDS:
        L, H = PO[(W, s)]["L"], PO[(W, s)]["H"]
        for tag, Z in (("c35", L), ("H", H)):
            TZ = tot(Z, M); kz = TZ.mean(0) + 3 * TZ.std(0); A = act(Z, P)
            for u in ((0, 2, 4) if tag == "c35" else (0, 2, 3, 4)):
                V = tag + (f"u{u}" if u else "")
                for N in (150, 50):
                    kept = sel_u(Z, kz, N, u); out[(W, s, N, V)] = grade(W, A[kept])
                    if u == 0: ov[(W, s, N, tag)] = np.mean([max(len(set(Z[a]) & set(Z[c])) for c in kept if c != a) for a in kept])
    print(W, flush=True)
pickle.dump(out, open(f"{C}/t334.pkl", "wb")); summary(out, VS)
for N in (150, 50): print(N, {tag: round(np.mean([v for k, v in ov.items() if k[2] == N and k[3] == tag]), 2) for tag in ("c35", "H")}, "mean max-overlap (players shared with the closest other kept lineup)")
