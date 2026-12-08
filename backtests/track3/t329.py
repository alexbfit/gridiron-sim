"""T3-29 (queue Q56): hill-climb on the re-correlated matrix (main R78: real role correlations inside each game, each
player's distribution kept). c35o / c35r = live 400 k3 + 35% on the original / corrected matrix; hcAo / hcAr = hcA
protocol (climb on draws 0-999, sort on all 2,000) on the original / corrected matrix."""
import os, sys, pickle, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import *  # noqa
from lib import rules
from scipy import stats
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "r78_main.py")).read()
exec(src[src.index("def target"):src.index("def main")])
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
VS = ("c35o", "c35r", "hcAo", "hcAr"); out = {}
for W in TUNE + HOLD:
    b, P, M = week(W); ids = sorted(M); X0 = np.stack([np.asarray(M[i], float) for i in ids], 1); X1 = recorr(X0, [P[i] for i in ids])
    MR = {i: X1[:, k].astype(np.float32) for k, i in enumerate(ids)}
    ok_ids = [i for i in M if (P[i].get("status") or "").upper() not in ("O", "OUT", "IR") and P[i]["salary"] and P[i]["proj"] >= 0.5]
    bypos = {}
    for i in ok_ids: bypos.setdefault(P[i]["pos"], []).append(i)
    proj = {i: np.full(1000, P[i]["proj"]) for i in P}
    for s in SEEDS:
        t0 = time.time(); L = [tuple(sorted(c)) for c in live(W, s, M)]; Ls = set(L)
        for tag, MM in (("o", M), ("r", MR)):
            T = tot(L, MM); k3 = T.mean(0) + 3 * T.std(0); D = {i: np.asarray(MM[i], np.float64)[:1000] for i in ok_ids}
            cl = {climb(list(L[j]), T[:1000, j].copy(), D, P, bypos, proj) for j in range(len(L))}; U = L + [c for c in cl if c not in Ls]
            TU = tot(U, MM); kU = TU.mean(0) + 3 * TU.std(0)
            for N in (150, 50):
                out[(W, s, N, "c35" + tag)] = grade(W, act([L[j] for j in select(L, k3, N)], P)); out[(W, s, N, "hcA" + tag)] = grade(W, act([U[j] for j in select(U, kU, N)], P))
        print(W, s, {V: round(out[(W, s, 150, V)][0], 1) for V in VS}, {V: round(out[(W, s, 50, V)][0], 1) for V in VS}, f"{time.time()-t0:.0f}s", flush=True)
pickle.dump(out, open(f"{C}/t329.pkl", "wb")); summary(out, VS)
