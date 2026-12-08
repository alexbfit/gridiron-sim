"""T3-53: QB-game floor refinements. Floors keyed by the QB's game (g, = Q21 f 0.8), by the QB's team (t: P(team is the
slate's top fantasy team) x N x f), or both (gt, game floor then team floor). f 0.8 / 1.2. argv: real | synthv <season>.
Paired vs plain k3 + 35% cap."""
import os, sys, pickle
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import *  # noqa
def fsel(L, k3, N, P, floors, cap=.35):
    capn = np.ceil(cap * N); used, kept = {}, []; o = np.argsort(-k3)
    q = [next(i for i in c if P[i]["pos"] == "QB") for c in L]; key = {"g": [P[i]["game"] for i in q], "t": [P[i]["team"] for i in q]}; cnt = {"g": {}, "t": {}}
    def fits(j): return all(used.get(i, 0) < capn for i in L[j])
    def add(j):
        kept.append(j)
        for k in cnt: cnt[k][key[k][j]] = cnt[k].get(key[k][j], 0) + 1
        for i in L[j]: used[i] = used.get(i, 0) + 1
    ks = set()
    for k, fl in floors:
        for x, need in sorted(fl.items(), key=lambda z: -z[1]):
            for j in o:
                if cnt[k].get(x, 0) >= need or len(kept) >= N: break
                if j not in ks and key[k][j] == x and fits(j): add(j); ks.add(j)
    for j in o:
        if len(kept) >= N: break
        if j not in ks and fits(j): add(j); ks.add(j)
    return kept
def shares(P, M, field):
    gs = sorted({P[i][field] for i in M if P[i]["pos"] != "DST" or field == "game"})
    G = np.stack([sum(np.asarray(M[i], float) for i in M if P[i][field] == g) for g in gs]); return dict(zip(gs, np.bincount(G.argmax(0), minlength=len(gs)) / G.shape[1]))
def variants(P, M, N):
    pg, pt = shares(P, M, "game"), shares(P, M, "team"); V = {"c35": []}
    for f in (.8, 1.2):
        fg = ("g", {g: np.ceil(p * N * f) for g, p in pg.items()}); ft = ("t", {t: np.ceil(p * N * f) for t, p in pt.items()})
        V[f"g{f}"] = [fg]; V[f"t{f}"] = [ft]; V[f"gt{f}"] = [fg, ft]
    return V
out = {}; MODE = sys.argv[1]
if MODE == "real":
    for W in TUNE + HOLD:
        b, P, M = week(W)
        for s in SEEDS:
            L = live(W, s, M); T = tot(L, M); k3 = T.mean(0) + 3 * T.std(0); A = act(L, P)
            for N in (150, 50):
                for V, fl in variants(P, M, N).items():
                    kept = fsel(L, k3, N, P, fl); out[(W, s, N, V)] = grade(W, A[kept])
                    if N == 50: out[(W, s, 20, V)] = grade(W, A[kept[0:40:2]])
        print(W, {V: round(np.mean([out[(W, s, 150, V)][0] for s in SEEDS]), 1) for V in ("c35", "g0.8", "t0.8", "gt0.8")}, flush=True)
    pickle.dump(out, open(f"{C}/t353_real.pkl", "wb")); summary(out, ("c35", "g0.8", "t0.8", "gt0.8", "g1.2", "t1.2", "gt1.2"), Ns=(150, 50, 20))
else:
    SEASON = int(sys.argv[2]); CAP = 46600
    from scipy.optimize import milp, LinearConstraint, Bounds
    from scipy.sparse import csr_matrix, vstack
    src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "t337.py")).read(); exec(src[src.index("def ok8"):src.index("def gen")])
    data = pickle.load(open(f"{C}/synthv_{SEASON}.pkl", "rb")); po = pickle.load(open(f"{C}/t337synthv_pools_{SEASON}.pkl", "rb"))
    for wk, d in sorted(data.items()):
        P, M = d["P"], d["M"]; ids = list(P); actv = np.array([P[i]["act"] for i in ids])
        A0, rl, rh = base_rows(P, ids, False); r = milp(-actv, constraints=LinearConstraint(A0, rl, rh), integrality=np.ones(len(ids)), bounds=Bounds(0, 1)); opt = float(actv @ (r.x > .5))
        for s in SEEDS:
            if (wk, s) not in po: continue
            L = po[(wk, s)]["L"]; T = tot(L, M); k3 = T.mean(0) + 3 * T.std(0); A = act(L, P)
            for N in (150, 50):
                for V, fl in variants(P, M, N).items(): out[(wk, s, N, V)] = A[fsel(L, k3, N, P, fl)].max() - opt
        print(SEASON, wk, flush=True)
    pickle.dump(out, open(f"{C}/t353_synthv_{SEASON}.pkl", "wb"))
    for N in (150, 50):
        for V in ("g0.8", "t0.8", "gt0.8", "g1.2", "t1.2", "gt1.2"):
            dd = np.array([out[(w, s, N, V)] - out[(w, s, N, "c35")] for (w, s, n_, v) in out if n_ == N and v == "c35"])
            print(f"synthv {SEASON} n {N} {V} vs c35: {dd.mean():+.2f} t {dd.mean() / (dd.std(ddof=1) / np.sqrt(len(dd)) + 1e-9):+.1f} w{(dd > 0).sum()}/l{(dd < 0).sum()} (n {len(dd)})")
