"""T3-132 (Q354): stack mix once the game links are right. Live 400 (31 cells), blend means injected into base_asof / new_asof.
(a) composition of k3 + 35% picks: QB+1, QB+2, bring-back (>= 1 skill player from the QB's opponent), double bring-back.
(b) forced bring-back quota on new_asof: at least q of the kept N have a bring-back (fill the quota in k3 order), q = .5 / .75 / 1.0.
Hit counts (top-0.1% / top-1%) and top-5 at n 150/50/20."""
import os, sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import *  # noqa
from rslib import resim
def comp(c, P):
    q = [i for i in c if P[i]["pos"] == "QB"]
    if not q: return 0, 0
    q = P[q[0]]; own = sum(1 for i in c if P[i]["pos"] in ("WR", "TE", "RB") and P[i]["team"] == q["team"]); bb = sum(1 for i in c if P[i]["pos"] in ("WR", "TE", "RB") and P[i]["team"] == q.get("opp"))
    return own, bb
def select_quota(L, score, N, flag, q, cap=.35):
    need = int(np.ceil(q * N)); capn = np.ceil(cap * N); used, kept, nf = {}, [], 0
    order = np.argsort(-np.asarray(score))
    for j in order:
        if len(kept) >= N: break
        if not flag[j] and (N - len(kept)) <= (need - nf): continue      # reserve the remaining slots for flagged lineups
        if all(used.get(i, 0) < capn for i in L[j]):
            kept.append(j); nf += int(flag[j])
            for i in L[j]: used[i] = used.get(i, 0) + 1
    return kept
inj = lambda MM, M: {i: (x * np.float32(np.mean(M[i]) / max(float(np.mean(x)), 1e-6)) if i in M and np.mean(x) > 0 else x) for i, x in MM.items()}
out = {}; mix = {}
for W in range(3, 14):
    b, P, M = week(W); Ms = {"base": inj(resim(W, "base_asof"), M), "new": inj(resim(W, "new_asof"), M)}
    for s in SEEDS:
        try: L = live(W, s, M)
        except FileNotFoundError: continue
        L = [c for c in L if all(i in Ms[a] for a in Ms for i in c)]; A = act(L, P); C = np.array([comp(c, P) for c in L]); bbf = C[:, 1] >= 1
        arms = {}
        for a in ("base", "new"):
            T = tot(L, Ms[a]); k3 = T.mean(0) + 3 * T.std(0); arms[a] = {N: select(L, k3, N) for N in (150, 50)}
            if a == "new":
                for q in (.5, .75, 1.0): arms[f"new_bb{q}"] = {N: select_quota(L, k3, N, bbf, q) for N in (150, 50)}
        for a, ks in arms.items():
            for N, kept in ks.items():
                for n_, kk in ({N: kept} if N == 150 else {50: kept, 20: kept[0:40:2]}).items():
                    x = A[kk]; cc = C[kk]; mix[(W, s, n_, a)] = ((cc[:, 0] >= 1).mean(), (cc[:, 0] >= 2).mean(), (cc[:, 1] >= 1).mean(), (cc[:, 1] >= 2).mean())
                    out[(W, s, n_, a)] = (float(np.sort(x)[-5:].mean()), int((x >= BARS[W]["top01"]).sum()) if W in BARS else 0, int((x >= BARS[W]["top1"]).sum()) if W in BARS else 0)
    print(W, flush=True)
arms_ = sorted({k[3] for k in out})
for N in (150, 50, 20):
    for a in arms_:
        ks = [(W, s) for (W, s, n_, aa) in out if n_ == N and aa == a]; m = np.array([mix[(W, s, N, a)] for W, s in ks]).mean(0)
        d = np.array([out[(W, s, N, a)][0] - out[(W, s, N, "base")][0] for W, s in ks])
        print(f"n {N:3} {a:10} QB+1 {m[0]:.2f} QB+2 {m[1]:.2f} BB {m[2]:.2f} BB2 {m[3]:.2f} | top5 vs base {d.mean():+.2f} t {d.mean()/(d.std(ddof=1)/np.sqrt(len(d))+1e-9):+.1f} | top.1% {sum(out[(W, s, N, a)][1] for W, s in ks)} top1% {sum(out[(W, s, N, a)][2] for W, s in ks)}")
