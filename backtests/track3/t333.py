"""T3-33: direct test of ranking on more sim draws (live idea: --matrix full = 10,000 draws), on the 2024-25 synthetic
classic slates rebuilt with 10,000 draws (t330b.py). Pool per week: the live-like 400 (t331 gen recipe, seed 7, built on
the first 2,000 draws as live does). Sort k3 + 35% on 1,000 / 2,000 / 10,000 draws. n 150 and 50 (and the 20-entry plan,
every other of the 50). Grading as T3-31 (gap to hindsight optimum, lineups within 10 of it). argv: season."""
import os, sys, pickle, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import *  # noqa
from scipy.optimize import milp, LinearConstraint, Bounds
from scipy.sparse import csr_matrix, vstack
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "t331.py")).read()
SEASON = int(sys.argv[1]); CAP = 46600
exec(src[src.index("def ok8"):src.index("def k3v")])
data = pickle.load(open(f"{C}/synth10000_{SEASON}.pkl", "rb")); out = {}
for wk, d in sorted(data.items()):
    t0 = time.time(); P, M = d["P"], d["M"]; ids = list(P); actv = np.array([P[i]["act"] for i in ids])
    A0, rl, rh = base_rows(P, ids, False); r = milp(-actv, constraints=LinearConstraint(A0, rl, rh), integrality=np.ones(len(ids)), bounds=Bounds(0, 1)); opt = float(actv @ (r.x > .5))
    M2 = {i: v[:2000] for i, v in M.items()}; L = gen(P, M2, ids, 7); T = tot(L, M); A = act(L, P)
    for nd in (1000, 2000, 10000):
        k3 = T[:nd].mean(0) + 3 * T[:nd].std(0)
        for N in (150, 50):
            kept = select(L, k3, N); a = A[kept]; out[(wk, N, nd)] = (float(a.max() - opt), int((a >= opt - 10).sum()), float(a.mean()))
            if N == 50: a = A[kept[0:40:2]]; out[(wk, 20, nd)] = (float(a.max() - opt), int((a >= opt - 10).sum()), float(a.mean()))
    print(SEASON, wk, {N: {nd: round(out[(wk, N, nd)][0], 1) for nd in (1000, 2000, 10000)} for N in (150, 50, 20)}, f"{time.time()-t0:.0f}s", flush=True)
    pickle.dump(out, open(f"{C}/t333_{SEASON}.pkl", "wb"))
for N in (150, 50, 20):
    for nd in (1000, 10000):
        dd = np.array([[out[(w, N, nd)][m] - out[(w, N, 2000)][m] for m in (0, 1, 2)] for w in data])
        se = lambda x: x.std(ddof=1) / np.sqrt(len(x)) + 1e-9
        print(f"{SEASON} n {N} draws {nd} vs 2000: gap {dd[:,0].mean():+.2f} t {dd[:,0].mean()/se(dd[:,0]):+.1f} w{(dd[:,0]>0).sum()}/l{(dd[:,0]<0).sum()} | within-10 {dd[:,1].mean():+.2f} | avg pts {dd[:,2].mean():+.2f} t {dd[:,2].mean()/se(dd[:,2]):+.1f}")
