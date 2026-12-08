"""T3-23: cross-fitted hill-climb. Climb every live candidate on draws 0-999 (set A) and, separately, on 1000-1999 (set B).
A-climbed lineups are scored by k3 on B, B-climbed by k3 on A (out-of-sample), live originals by k3 on all 2,000.
xfit = live 400 + both climbed sets, sorted by those scores, 35% cap. xfitA = only the A-climbed set (scored on B).
hcA (T3-17) repeated as reference."""
import os, sys, pickle, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import *  # noqa
from lib import rules
def k3v(t): return t.mean() + 3 * t.std()
def climb(c, t, D, P, bypos, proj):
    cur = k3v(t)
    for it in range(6):
        best = (cur, None); sal = sum(P[i]["salary"] for i in c)
        for k, i in enumerate(c):
            for r in bypos.get(P[i]["pos"], []):
                if r in c or sal - P[i]["salary"] + P[r]["salary"] > 50000: continue
                v = k3v(t - D.get(i, proj[i]) + D[r])
                if v > best[0] + 1e-6:
                    cc = c[:k] + [r] + c[k + 1:]
                    if rules(cc, P)["ok"]: best = (v, (k, r))
        if best[1] is None: break
        k, r = best[1]; t = t - D.get(c[k], proj[c[k]]) + D[r]; c = c[:k] + [r] + c[k + 1:]; cur = best[0]
    return tuple(sorted(c))
VS = ("c35", "hcA", "xfitA", "xfit"); out = {}
for W in TUNE + HOLD:
    b, P, M = week(W)
    ok_ids = [i for i in M if (P[i].get("status") or "").upper() not in ("O", "OUT", "IR") and P[i]["salary"] and P[i]["proj"] >= 0.5]
    bypos = {}
    for i in ok_ids: bypos.setdefault(P[i]["pos"], []).append(i)
    DF = {i: np.asarray(M[i], np.float64) for i in ok_ids}; proj = {i: np.full(1000, P[i]["proj"]) for i in P}
    for s in SEEDS:
        t0 = time.time(); L = [tuple(sorted(c)) for c in live(W, s, M)]; Ls = set(L); T = tot(L, M); k3 = T.mean(0) + 3 * T.std(0)
        cl = {}
        for h, sl in (("A", slice(0, 1000)), ("B", slice(1000, 2000))):
            D = {i: v[sl] for i, v in DF.items()}
            cl[h] = [c for c in {climb(list(L[j]), T[sl, j].copy(), D, P, bypos, proj) for j in range(len(L))} if c not in Ls]
        def k3on(Z, sl): TT = tot(Z, M)[sl]; return TT.mean(0) + 3 * TT.std(0)
        A_, B_ = cl["A"], cl["B"]
        U1 = L + A_; s1 = np.concatenate([k3, k3on(A_, slice(1000, 2000))]) if A_ else k3
        Bn = [c for c in B_ if c not in set(A_)]; U2 = L + A_ + Bn
        s2 = np.concatenate([k3] + ([k3on(A_, slice(1000, 2000))] if A_ else []) + ([k3on(Bn, slice(0, 1000))] if Bn else []))
        UA = L + A_; sA = np.concatenate([k3, k3on(A_, slice(0, 2000))]) if A_ else k3
        for N in (150, 50):
            out[(W, s, N, "c35")] = grade(W, act([L[j] for j in select(L, k3, N)], P))
            for V, (U, sc) in dict(hcA=(UA, sA), xfitA=(U1, s1), xfit=(U2, s2)).items(): out[(W, s, N, V)] = grade(W, act([U[j] for j in select(U, sc, N)], P))
        print(W, s, {V: round(out[(W, s, 150, V)][0], 1) for V in VS}, {V: round(out[(W, s, 50, V)][0], 1) for V in VS}, f"{time.time()-t0:.0f}s", flush=True)
pickle.dump(out, open(f"{C}/t323.pkl", "wb")); summary(out, VS)
