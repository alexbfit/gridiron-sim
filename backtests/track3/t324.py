"""T3-24: iterated local search. Like hcA (climb on draws 0-999, sort k3 on all 2,000), but after a climb converges, kick
(replace 2 random non-QB players with random same-position players, salary <= 50K, rules ok), re-climb, keep if k3 on A
improves; 4 kicks per lineup. Variants: hcA (reference), ils (best of kicks added), ilsall (every kicked local optimum
added). rng = builder seed."""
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
    return c, t, cur
def kick(c, t, D, P, bypos, proj, rng):
    for _ in range(30):
        cc = list(c); tt = t.copy(); ks = rng.choice([k for k in range(9) if P[c[k]]["pos"] != "QB"], 2, replace=False)
        for k in ks:
            r = bypos[P[c[k]]["pos"]][rng.integers(len(bypos[P[c[k]]["pos"]]))]
            if r in cc: break
            tt = tt - D.get(cc[k], proj[cc[k]]) + D[r]; cc[k] = r
        else:
            if sum(P[i]["salary"] for i in cc) <= 50000 and rules(cc, P)["ok"]: return cc, tt
    return None
VS = ("c35", "hcA", "ils", "ilsall"); out = {}
for W in TUNE + HOLD:
    b, P, M = week(W)
    ok_ids = [i for i in M if (P[i].get("status") or "").upper() not in ("O", "OUT", "IR") and P[i]["salary"] and P[i]["proj"] >= 0.5]
    bypos = {}
    for i in ok_ids: bypos.setdefault(P[i]["pos"], []).append(i)
    D = {i: np.asarray(M[i], np.float64)[:1000] for i in ok_ids}; proj = {i: np.full(1000, P[i]["proj"]) for i in P}
    for s in SEEDS:
        t0 = time.time(); rng = np.random.default_rng(s); L = [tuple(sorted(c)) for c in live(W, s, M)]; Ls = set(L); T = tot(L, M); k3 = T.mean(0) + 3 * T.std(0)
        hc, ils, alls = set(), set(), set()
        for j in range(len(L)):
            c, t, v = climb(list(L[j]), T[:1000, j].copy(), D, P, bypos, proj); hc.add(tuple(sorted(c))); best = (v, c)
            for _ in range(4):
                kk = kick(best[1], np.sum([D.get(i, proj[i]) for i in best[1]], 0), D, P, bypos, proj, rng)
                if kk is None: continue
                c2, t2, v2 = climb(kk[0], kk[1], D, P, bypos, proj); alls.add(tuple(sorted(c2)))
                if v2 > best[0]: best = (v2, c2)
            ils.add(tuple(sorted(best[1])))
        pools = {"hcA": L + [c for c in hc if c not in Ls], "ils": L + [c for c in hc | ils if c not in Ls], "ilsall": L + [c for c in hc | ils | alls if c not in Ls]}
        for N in (150, 50):
            out[(W, s, N, "c35")] = grade(W, act([L[j] for j in select(L, k3, N)], P))
            for V, U in pools.items(): TU = tot(U, M); out[(W, s, N, V)] = grade(W, act([U[j] for j in select(U, TU.mean(0) + 3 * TU.std(0), N)], P))
        print(W, s, {V: len(U) for V, U in pools.items()}, {V: round(out[(W, s, 150, V)][0], 1) for V in VS}, {V: round(out[(W, s, 50, V)][0], 1) for V in VS}, f"{time.time()-t0:.0f}s", flush=True)
pickle.dump(out, open(f"{C}/t324.pkl", "wb")); summary(out, VS)
