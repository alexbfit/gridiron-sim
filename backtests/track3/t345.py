"""T3-45: the builder's candidate randomness (score x (1 + z x N(0,1) x sd/proj), live z = 0.15), on the synthetic
slates: z 0.15 vs 0.30 vs 0.45, 400 candidates, seeds 7 and 11, same k3 + 35% selection. Paired vs z 0.15 (gap to the
hindsight optimum), n 150 / 50 / entered 20. argv: season."""
import os, sys, pickle, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import *  # noqa
from scipy.optimize import milp, LinearConstraint, Bounds
from scipy.sparse import csr_matrix, vstack
SEASON = int(sys.argv[1]); CAP = 46600
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "t337.py")).read(); g = src[src.index("def ok8"):src.index("def k3v")]
exec(g.replace("def gen(P, M, ids, seed, n_cand=400):", "def gen(P, M, ids, seed, n_cand=400, z=.15):").replace("sc = base * (1 + .15 *", "sc = base * (1 + z *"))
data = pickle.load(open(f"{C}/synth_{SEASON}.pkl", "rb")); po = pickle.load(open(f"{C}/t337_pools_{SEASON}.pkl", "rb")); out = {}
for wk, d in sorted(data.items()):
    P, M = d["P"], d["M"]; ids = list(P); actv = np.array([P[i]["act"] for i in ids])
    A0, rl, rh = base_rows(P, ids, False); r = milp(-actv, constraints=LinearConstraint(A0, rl, rh), integrality=np.ones(len(ids)), bounds=Bounds(0, 1)); opt = float(actv @ (r.x > .5))
    for s in (7, 11):
        t0 = time.time()
        for z in (.15, .30, .45):
            L = po[(wk, s)]["L"] if z == .15 and (wk, s) in po else gen(P, M, ids, s, z=z)
            T = tot(L, M); A = act(L, P); k3 = T.mean(0) + 3 * T.std(0)
            for N in (150, 50):
                kept = select(L, k3, N); out[(wk, s, N, z)] = A[kept].max() - opt
                if N == 50: out[(wk, s, 20, z)] = A[kept[0:40:2]].max() - opt
            out[(wk, s, "pool", z)] = A.max() - opt
        print(SEASON, wk, s, {z: round(out[(wk, s, 150, z)], 1) for z in (.15, .3, .45)}, f"{time.time()-t0:.0f}s", flush=True)
    pickle.dump(out, open(f"{C}/t345_{SEASON}.pkl", "wb"))
for N in (150, 50, 20, "pool"):
    for z in (.30, .45):
        dd = np.array([out[(w, s, N, z)] - out[(w, s, N, .15)] for (w, s, n_, zz) in out if n_ == N and zz == .15])
        print(f"{SEASON} n {N} z {z} vs 0.15: {dd.mean():+.2f} t {dd.mean() / (dd.std(ddof=1) / np.sqrt(len(dd)) + 1e-9):+.1f} w{(dd > 0).sum()}/l{(dd < 0).sum()}")
