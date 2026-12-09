"""T3-92 (Q203): game-score SD fix. (a) pair table: live stored vs re-sim old SDs vs re-sim new SDs vs real 2026; (b) opp-offense
and own-offense/own-DST corr; (c) re-rank the live 400 pools by k3 + 35% on re-sim old vs new, gap to hindsight optimum, 3 seeds."""
import os, sys, pickle, numpy as np, collections, warnings; warnings.filterwarnings("ignore")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import *  # noqa
from rslib import resim
from milp3 import setup, solve
from scipy import stats
exec(open(os.path.dirname(os.path.abspath(__file__)) + "/t386.py").read().split("sim = collections")[0].split('from scipy import stats')[1])
G = os.path.dirname(os.path.abspath(__file__)) + "/gen"
pairs = {a: collections.defaultdict(list) for a in ("live", "old", "new")}; gc = {a: [[], []] for a in pairs}; out = {}
for W in range(3, 14):
    b, P, M = week(W); Ms = {"live": M, "old": resim(W, "old"), "new": resim(W, "new")}
    ids = [i for i in M if i in Ms["old"] and i in Ms["new"] and ((P[i].get("proj") or 0) >= 3 or P[i]["pos"] == "DST")]
    for a, MM in Ms.items():
        X = np.stack([np.asarray(MM[i], float) for i in ids], 1); Z = stats.norm.ppf((stats.rankdata(X, axis=0) - .5) / X.shape[0]); Cm = np.nan_to_num(np.corrcoef(Z.T))
        for x in range(len(ids)):
            for y in range(x + 1, len(ids)):
                if P[ids[x]]["game"] == P[ids[y]]["game"]: pairs[a][cat(P[ids[x]], P[ids[y]])].append(Cm[x, y])
        for g in sorted({P[i]["game"] for i in ids}):
            ts = sorted({P[i]["team"] for i in ids if P[i]["game"] == g})
            if len(ts) != 2: continue
            off = [sum(np.asarray(MM[i], float) for i in ids if P[i]["team"] == t and P[i]["pos"] in ("QB", "RB", "WR", "TE")) for t in ts]
            dst = [[i for i in ids if P[i]["team"] == t and P[i]["pos"] == "DST"] for t in ts]
            gc[a][0].append(np.corrcoef(off[0], off[1])[0, 1])
            if dst[0]: gc[a][1].append(np.corrcoef(off[0], np.asarray(MM[dst[0][0]], float))[0, 1])
    S = setup(P, M, 0, 0); av = np.array([P[i]["act"] or 0 for i in S["ids"]]); opt = av[list(solve(S, av))].sum()
    for s in SEEDS:
        try: L = live(W, s, M)
        except FileNotFoundError: continue
        L = [c for c in L if all(i in Ms["old"] and i in Ms["new"] for i in c)]; A = act(L, P)
        for a in ("live", "old", "new"):
            T = tot(L, Ms[a]); k3 = T.mean(0) + 3 * T.std(0)
            for N in (150, 50):
                kept = select(L, k3, N); out[(W, s, N, a)] = A[kept].max() - opt
                if N == 50: out[(W, s, 20, a)] = A[kept[0:40:2]].max() - opt
    print(W, flush=True)
print(f"{'cat':14} {'live':>6} {'old':>6} {'new':>6} | real24 real25")
for c in sorted(FIT, key=lambda c: -len(pairs['old'][c]))[:22]:
    print(f"{c:14} " + " ".join(f"{np.mean(pairs[a][c]):6.3f}" for a in ("live", "old", "new")) + f" | {FIT[c][0]:6.3f} {FIT[c][1]:6.3f}")
for a in gc: print(a, "opp offense corr %.3f, own offense-own DST %.3f" % (np.mean(gc[a][0]), np.mean(gc[a][1])))
for N in (150, 50, 20):
    for a, b_ in (("new", "old"), ("old", "live")):
        d = np.array([out[(W, s, N, a)] - out[(W, s, N, b_)] for (W, s, n_, v) in out if n_ == N and v == a])
        print(f"re-rank n {N} {a} vs {b_}: {d.mean():+.2f} t {d.mean()/(d.std(ddof=1)/np.sqrt(len(d))+1e-9):+.1f} w{(d>0).sum()}/l{(d<0).sum()} (n {len(d)})")
