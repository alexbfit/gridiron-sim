"""T3-19 (queue Q41): hill-climb objective variants. Climb every live candidate on draws 0-999 (split protocol of T3-15),
add to the live 400, sort by k3 on all 2,000, 35% cap. Objectives: k3 (= hcx), k5 (mean + 5 sd), t01 (share of draws
above the week's fitted top-0.1% field line, fieldfit fit_bar01, ties by k3), p99 (99th percentile)."""
import os, sys, pickle, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import *  # noqa
from lib import rules
OBJ = {"k3": lambda t, bar: t.mean() + 3 * t.std(), "k5": lambda t, bar: t.mean() + 5 * t.std(),
       "t01": lambda t, bar: (t >= bar).mean() + 1e-5 * (t.mean() + 3 * t.std()), "p99": lambda t, bar: np.partition(t, 989)[989]}
def climb(c, t, D, P, bypos, proj, f, bar):
    cur = f(t, bar)
    for it in range(6):
        best = (cur, None); sal = sum(P[i]["salary"] for i in c)
        for k, i in enumerate(c):
            for r in bypos.get(P[i]["pos"], []):
                if r in c or sal - P[i]["salary"] + P[r]["salary"] > 50000: continue
                v = f(t - D.get(i, proj[i]) + D[r], bar)
                if v > best[0] + 1e-9:
                    cc = c[:k] + [r] + c[k + 1:]
                    if rules(cc, P)["ok"]: best = (v, (k, r))
        if best[1] is None: break
        k, r = best[1]; t = t - D.get(c[k], proj[c[k]]) + D[r]; c = c[:k] + [r] + c[k + 1:]; cur = best[0]
    return tuple(sorted(c))
VS = ("c35",) + tuple(f"h_{o}" for o in OBJ); out = {}
for W in TUNE + HOLD:
    b, P, M = week(W); bar = np.load(f"{C}/fieldfit_{W}.npz")["fit_bar01"][:1000]
    ok_ids = [i for i in M if (P[i].get("status") or "").upper() not in ("O", "OUT", "IR") and P[i]["salary"] and P[i]["proj"] >= 0.5]
    bypos = {}
    for i in ok_ids: bypos.setdefault(P[i]["pos"], []).append(i)
    DA = {i: np.asarray(M[i], np.float64)[:1000] for i in ok_ids}; proj = {i: np.full(1000, P[i]["proj"]) for i in P}
    for s in SEEDS:
        t0 = time.time(); L = [tuple(sorted(c)) for c in live(W, s, M)]; T = tot(L, M); Ls = set(L); k3 = T.mean(0) + 3 * T.std(0); A = act(L, P)
        for N in (150, 50): out[(W, s, N, "c35")] = grade(W, A[select(L, k3, N)])
        for o, f in OBJ.items():
            cl = {climb(list(L[j]), T[:1000, j].copy(), DA, P, bypos, proj, f, bar) for j in range(len(L))}
            U = L + [c for c in cl if c not in Ls]; TU = tot(U, M); kU = TU.mean(0) + 3 * TU.std(0); AU = act(U, P)
            for N in (150, 50): out[(W, s, N, f"h_{o}")] = grade(W, AU[select(U, kU, N)])
        print(W, s, {V: round(out[(W, s, 150, V)][0], 1) for V in VS}, {V: round(out[(W, s, 50, V)][0], 1) for V in VS}, f"{time.time()-t0:.0f}s", flush=True)
pickle.dump(out, open(f"{C}/t319.pkl", "wb")); summary(out, VS)
