"""T3-35: climb only the non-stack slots (QB, his 2+ WR/TE stack mates and the bring-back player stay fixed), hcA protocol.
T3-17 doc: clean hill-climb comparison (follows T3-13/T3-15). All sorts on the full 2,000 draws. c35 = live 400;
hcF = live 400 + every live candidate climbed on all 2,000 draws; hcA = live 400 + climbed on draws 0-999 only (less
noise-fitting). Single swaps, builder rules, TE 1, max 6 steps. k3 + 35%."""
import os, sys, pickle, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import *  # noqa
from lib import rules
def k3v(t): return t.mean() + 3 * t.std()
def climb(c, t, D, P, bypos, proj):
    cur = k3v(t); qb = next(P[i] for i in c if P[i]["pos"] == "QB")
    fixed = {i for i in c if P[i]["pos"] == "QB" or (P[i]["team"] == qb["team"] and P[i]["pos"] in ("WR", "TE")) or (P[i]["team"] == qb["opp"] and P[i]["pos"] != "DST")}
    for it in range(6):
        best = (cur, None); sal = sum(P[i]["salary"] for i in c)
        for k, i in enumerate(c):
            if i in fixed: continue
            for r in bypos.get(P[i]["pos"], []):
                if r in c or sal - P[i]["salary"] + P[r]["salary"] > 50000: continue
                v = k3v(t - D.get(i, proj[i]) + D[r])
                if v > best[0] + 1e-6:
                    cc = c[:k] + [r] + c[k + 1:]
                    if rules(cc, P)["ok"]: best = (v, (k, r))
        if best[1] is None: break
        k, r = best[1]; t = t - D.get(c[k], proj[c[k]]) + D[r]; c = c[:k] + [r] + c[k + 1:]; cur = best[0]
    return tuple(sorted(c))
VS = ("c35", "hcS"); out = {}
for W in TUNE + HOLD:
    b, P, M = week(W)
    ok_ids = [i for i in M if (P[i].get("status") or "").upper() not in ("O", "OUT", "IR") and P[i]["salary"] and P[i]["proj"] >= 0.5]
    bypos = {}
    for i in ok_ids: bypos.setdefault(P[i]["pos"], []).append(i)
    DF = {i: np.asarray(M[i], np.float64) for i in ok_ids}; DA = {i: v[:1000] for i, v in DF.items()}
    for s in SEEDS:
        t0 = time.time(); L = live(W, s, M); T = tot(L, M); k3 = T.mean(0) + 3 * T.std(0); A = act(L, P); Ls = set(tuple(sorted(c)) for c in L)
        pools = {}
        for tag, D, n in (("hcS", DA, 1000),):
            proj = {i: np.full(n, P[i]["proj"]) for i in P}
            cl = {climb(list(L[j]), T[:n, j].copy(), D, P, bypos, proj) for j in range(len(L))}
            U = L + [c for c in cl if c not in Ls]; TU = tot(U, M); pools[tag] = (U, TU.mean(0) + 3 * TU.std(0), act(U, P))
        for N in (150, 50):
            out[(W, s, N, "c35")] = grade(W, A[select(L, k3, N)])
            for tag, (U, kU, AU) in pools.items(): out[(W, s, N, tag)] = grade(W, AU[select(U, kU, N)])
        print(W, s, {V: round(out[(W, s, 150, V)][0], 1) for V in VS}, {V: round(out[(W, s, 50, V)][0], 1) for V in VS}, f"{time.time()-t0:.0f}s", flush=True)
pickle.dump(out, open(f"{C}/t335.pkl", "wb")); summary(out, VS)
