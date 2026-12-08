"""RM6 (Q19): how stable is the k3 selection to the sim draws? Only one 2,000-draw matrix per week exists, so: k3 on draw
halves A (0-999) and B (1000-1999) and on 4 quarter-blocks, 35% cap, live 400 seeds 7/11/13. Report overlap of the chosen
n with the full-matrix choice, and the gap to 1st for each, to size the 'draw noise' inside every k3 result."""
import os, sys, json, pickle
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
import numpy as np
C = paths.cache("weekly"); bars = {int(k): v for k, v in json.load(open(f"{C}/bars.json")).items()}
def sel(key, cands, N):
    cap, used, kept = np.ceil(.35 * N), {}, []
    for j in np.argsort(-key):
        if len(kept) >= N: break
        if all(used.get(i, 0) < cap for i in cands[j]):
            kept.append(j)
            for i in cands[j]: used[i] = used.get(i, 0) + 1
    return kept
BL = {"full": slice(0, 2000), "A": slice(0, 1000), "B": slice(1000, 2000), "q1": slice(0, 500), "q2": slice(500, 1000), "q3": slice(1000, 1500), "q4": slice(1500, 2000)}
out = {}
for W in (3, 4, 5, 6, 8, 10, 11, 12):
    b7 = pickle.load(open(f"{C}/pool_{W}_7.pkl", "rb")); P, M = b7["players"], b7["matrix"]; S = len(next(iter(M.values())))
    dr = lambda i: np.asarray(M[i], float) if i in M else np.full(S, P[i]["proj"])
    for s in (7, 11, 13):
        b = b7 if s == 7 else pickle.load(open(f"{C}/pool_{W}_{s}.pkl", "rb")); cands = [tuple(c) for c in b["cands"] if len(c) == 9]
        T = np.stack([sum(dr(i) for i in c) for c in cands], 1); A = np.array([sum(P[i]["act"] or 0 for i in c) for c in cands])
        for N in (150, 50):
            ks = {k: sel(T[v].mean(0) + 3 * T[v].std(0), cands, N) for k, v in BL.items()}
            for k, kp in ks.items(): out[(W, s, N, k)] = (A[kp].max() - bars[W]["first"], len(set(kp) & set(ks["full"])) / len(ks["full"]), len(set(kp) & set(ks["B" if k == "A" else "A"])) / len(kp))
for N in (150, 50):
    for k in BL:
        g = [np.mean([out[(W, s, N, k)][0] for W in (3, 4, 5, 6, 8, 10, 11, 12)]) for s in (7, 11, 13)]
        print(f"n {N} {k:4} gap {np.mean(g):+.1f} | overlap with full {np.mean([v[1] for kk, v in out.items() if kk[2] == N and kk[3] == k]):.2f}"
              + (f" | A vs B overlap {np.mean([v[2] for kk, v in out.items() if kk[2] == N and kk[3] == 'A']):.2f}" if k == "A" else ""))
    d = [out[(W, s, N, "A")][0] - out[(W, s, N, "B")][0] for W in (3, 4, 5, 6, 8, 10, 11, 12) for s in (7, 11, 13)]
    print(f"n {N} half-vs-half gap diff sd per week-seed {np.std(d):.1f}, quarter gap sd {np.mean([np.std([out[(W, s, N, q)][0] for q in ('q1','q2','q3','q4')]) for W in (3,4,5,6,8,10,11,12) for s in (7,11,13)]):.1f}")
for N in (150, 50):
    for lab, ws in (("tune", (3, 4, 5, 6)), ("hold", (8, 10, 11, 12))):
        f = lambda ks: np.mean([out[(W, s, N, k)][0] for W in ws for s in (7, 11, 13) for k in ks])
        print(f"n {N} {lab}: 2000 draws {f(['full']):+.1f} | 1000 {f(['A','B']):+.1f} | 500 {f(['q1','q2','q3','q4']):+.1f}")
