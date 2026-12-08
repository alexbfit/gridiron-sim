"""T3-44: re-check the live settings on the 35 synthetic weeks (saved T3-37 pools): final sort k3 vs mean, k2, k4, p99 and
exposure cap 25 / 35 / 50%, n 150 / 50 / entered 20 (every other of the 50). Paired vs k3 + 35%. argv: season."""
import os, sys, pickle
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import *  # noqa
from scipy.optimize import milp, LinearConstraint, Bounds
from scipy.sparse import csr_matrix, vstack
SEASON = int(sys.argv[1]); CAP = 46600
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "t337.py")).read(); exec(src[src.index("def ok8"):src.index("def gen")])
data = pickle.load(open(f"{C}/synth_{SEASON}.pkl", "rb")); po = pickle.load(open(f"{C}/t337_pools_{SEASON}.pkl", "rb")); out = {}
VS = dict(k3c35=("k3", .35), mean=("mean", .35), k2=("k2", .35), k4=("k4", .35), p99=("p99", .35), k3c25=("k3", .25), k3c50=("k3", .50))
for wk, d in sorted(data.items()):
    P, M = d["P"], d["M"]; ids = list(P); actv = np.array([P[i]["act"] for i in ids])
    A0, rl, rh = base_rows(P, ids, False); r = milp(-actv, constraints=LinearConstraint(A0, rl, rh), integrality=np.ones(len(ids)), bounds=Bounds(0, 1)); opt = float(actv @ (r.x > .5))
    for s in SEEDS:
        if (wk, s) not in po: continue
        L = po[(wk, s)]["L"]; T = tot(L, M); A = act(L, P); m, sd = T.mean(0), T.std(0)
        sc = dict(k3=m + 3 * sd, mean=m, k2=m + 2 * sd, k4=m + 4 * sd, p99=np.percentile(T, 99, 0))
        for V, (k, cap) in VS.items():
            for N in (150, 50):
                kept = select(L, sc[k], N, cap); out[(wk, s, N, V)] = A[kept].max() - opt
                if N == 50: out[(wk, s, 20, V)] = A[kept[0:40:2]].max() - opt
for N in (150, 50, 20):
    for V in list(VS)[1:]:
        dd = np.array([out[(w, s, N, V)] - out[(w, s, N, "k3c35")] for (w, s, n_, v) in out if n_ == N and v == "k3c35"])
        print(f"{SEASON} n {N} {V:6} vs k3c35: {dd.mean():+.2f} t {dd.mean() / (dd.std(ddof=1) / np.sqrt(len(dd)) + 1e-9):+.1f} w{(dd > 0).sum()}/l{(dd < 0).sum()}")
