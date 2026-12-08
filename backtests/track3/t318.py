"""T3-18 (queue Q31): do the n-150 leads add up? Factors: F = QB-game floor (RM4 Q21, f 0.8: lineups whose QB is in game
g >= ptop(g) x n x 0.8, ptop = share of draws where g is the slate's top fantasy game), H = hill-climb (hcx: climb every
live candidate on draws 0-999, add to the pool, sort on all 2,000), K = chalk30 (30% of n reserved for MILP-per-draw
extras holding one of the 2 highest-owned RBs). All 8 combinations, k3 + one joint 35% cap, seeds 7/11/13, n 150 and 50,
plus n50of150 = the 50 best-k3 lineups of the n-150 set. Climbed pools are cached for Q41 (t318_pools.pkl)."""
import os, sys, pickle, time, itertools
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import *  # noqa
from lib import rules
import milp3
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
def choose(U, kU, E, kE, N, P, floor=None, rE=0.0, cap=.35):
    capn = np.ceil(cap * N); used, kept, seen = {}, [], set(); g = {}
    def fits(c): return c not in seen and all(used.get(i, 0) < capn for i in c)
    def add(c):
        kept.append(c); seen.add(c); q = qgame(c, P); g[q] = g.get(q, 0) + 1
        for i in c: used[i] = used.get(i, 0) + 1
    if E is not None:
        for j in np.argsort(-kE):
            if len(kept) >= round(rE * N): break
            if fits(E[j]): add(E[j])
    oU = np.argsort(-kU)
    if floor:
        for gm, need in sorted(floor.items(), key=lambda x: -x[1]):
            for j in oU:
                if g.get(gm, 0) >= need or len(kept) >= N: break
                if qgame(U[j], P) == gm and fits(U[j]): add(U[j])
    for j in oU:
        if len(kept) >= N: break
        if fits(U[j]): add(U[j])
    return kept
QG = {}
def qgame(c, P):
    if c not in QG: QG[c] = next(P[i]["game"] for i in c if P[i]["pos"] == "QB")
    return QG[c]
out = {}; cache = {}
for W in TUNE + HOLD:
    b, P, M = week(W); S = milp3.setup(P, M); X, ids, pos = S["X"], S["ids"], S["pos"]
    ok_ids = [i for i in M if (P[i].get("status") or "").upper() not in ("O", "OUT", "IR") and P[i]["salary"] and P[i]["proj"] >= 0.5]
    bypos = {}
    for i in ok_ids: bypos.setdefault(P[i]["pos"], []).append(i)
    DA = {i: np.asarray(M[i], np.float64)[:1000] for i in ok_ids}; proj = {i: np.full(1000, P[i]["proj"]) for i in P}
    games = sorted({P[i]["game"] for i in M}); G = np.stack([sum(np.asarray(M[i], float) for i in M if P[i]["game"] == g) for g in games])
    ptop = dict(zip(games, np.bincount(G.argmax(0), minlength=len(games)) / G.shape[1]))
    rb = [k for k in np.argsort(-np.array([P[i]["own"] for i in ids])) if pos[k] == "RB"][:2]; chalk = [(np.isin(np.arange(S["n"]), rb).astype(float), 1, np.inf)]
    for s in SEEDS:
        t0 = time.time(); off = {7: 0, 11: 400, 13: 800}[s]
        L = live(W, s, M); T = tot(L, M); Ls = set(tuple(sorted(c)) for c in L); L = [tuple(sorted(c)) for c in L]
        cl = {climb(list(L[j]), T[:1000, j].copy(), DA, P, bypos, proj) for j in range(len(L))}
        H = L + [c for c in cl if c not in Ls]
        E = set()
        for d in range(off, off + 400):
            r = milp3.solve(S, X[d], chalk)
            if r: E.add(tuple(sorted(ids[k] for k in r)))
        E = list(E); cache[(W, s)] = dict(L=L, H=H, E=E)
        k = lambda Z: (lambda TT: TT.mean(0) + 3 * TT.std(0))(tot(Z, M))
        kL, kH, kE = k(L), k(H), k(E)
        for f, h, kk in itertools.product((0, 1), repeat=3):
            V = ("F" if f else "") + ("H" if h else "") + ("K" if kk else "") or "c35"
            U, kU = (H, kH) if h else (L, kL)
            for N in (150, 50):
                fl = {g: np.ceil(p * N * .8) for g, p in ptop.items()} if f else None
                kept = choose(U, kU, E if kk else None, kE, N, P, fl, .30 if kk else 0)
                out[(W, s, N, V)] = grade(W, act(kept, P))
                if N == 150:
                    TK = tot(kept, M); k50 = TK.mean(0) + 3 * TK.std(0); out[(W, s, 51, V)] = grade(W, act([kept[j] for j in np.argsort(-k50)[:50]], P))
        print(W, s, {V: round(out[(W, s, 150, V)][0], 1) for V in ("c35", "F", "H", "K", "FH", "FK", "HK", "FHK")}, f"{time.time()-t0:.0f}s", flush=True)
pickle.dump(cache, open(f"{C}/t318_pools.pkl", "wb")); pickle.dump(out, open(f"{C}/t318.pkl", "wb"))
summary(out, ("c35", "F", "H", "K", "FH", "FK", "HK", "FHK"), Ns=(150, 50, 51))
