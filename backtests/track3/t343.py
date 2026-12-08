"""T3-43: QB-game floor sweep (RM4 Q21) on the saved synthetic pools (T3-37), f 0.4 / 0.8 / 1.2, n 150 and 50, paired vs c35.
argv: season [dataset prefix synth|synthv]."""
import os, sys, pickle
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import *  # noqa
from scipy.optimize import milp, LinearConstraint, Bounds
from scipy.sparse import csr_matrix, vstack
SEASON = int(sys.argv[1]); DS = sys.argv[2] if len(sys.argv) > 2 else "synth"; CAP = 46600
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "t337.py")).read()
exec(src[src.index("def ok8"):src.index("def gen")]); exec(src[src.index("def sel_u"):src.index("out = {}; VS")])
data = pickle.load(open(f"{C}/{DS}_{SEASON}.pkl", "rb")); po = pickle.load(open(f"{C}/t337{'' if DS == 'synth' else DS}_pools_{SEASON}.pkl", "rb")); out = {}
for wk, d in sorted(data.items()):
    P, M = d["P"], d["M"]; ids = list(P); actv = np.array([P[i]["act"] for i in ids])
    A0, rl, rh = base_rows(P, ids, False); r = milp(-actv, constraints=LinearConstraint(A0, rl, rh), integrality=np.ones(len(ids)), bounds=Bounds(0, 1)); opt = float(actv @ (r.x > .5))
    games = sorted({P[i]["game"] for i in P}); G = np.stack([sum(M[i].astype(float) for i in P if P[i]["game"] == g) for g in games]); ptop = dict(zip(games, np.bincount(G.argmax(0), minlength=len(games)) / G.shape[1]))
    for s in SEEDS:
        if (wk, s) not in po: continue
        L = po[(wk, s)]["L"]; T = tot(L, M); k3 = T.mean(0) + 3 * T.std(0)
        for N in (150, 50):
            for f in (0, .4, .8, 1.2):
                fl = {g: np.ceil(p * N * f) for g, p in ptop.items()} if f else None
                a = act([L[j] for j in sel_u(L, k3, N, 0, floor=fl, P=P)], P); out[(wk, s, N, f)] = a.max() - opt
for N in (150, 50):
    for f in (.4, .8, 1.2):
        dd = np.array([out[(w, s, N, f)] - out[(w, s, N, 0)] for (w, s, n_, ff) in out if n_ == N and ff == 0])
        print(f"{DS} {SEASON} n {N} floor {f} vs c35: {dd.mean():+.2f} t {dd.mean() / (dd.std(ddof=1) / np.sqrt(len(dd)) + 1e-9):+.1f} w{(dd > 0).sum()}/l{(dd < 0).sum()} (n {len(dd)})")
