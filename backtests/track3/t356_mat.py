"""T3-56 helper: seed-7 matrix with the shared per-game pace factor (main R120 / showdown gfactor.py), opponents' offense corr
target 0.22, means kept. Writes cache/weekly/gfmat_<W>.pkl = {id: draws}."""
import os, sys, pickle, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import *  # noqa
import gfactor
for W in (3, 4, 5, 6, 8, 10, 11, 12):
    b, P, M = week(W); ids = list(M); X0 = np.stack([np.asarray(M[i], np.float32) for i in ids], 1); pl = [dict(team=P[i]["team"], pos=P[i]["pos"]) for i in ids]
    games = collections.defaultdict(list)
    for k, i in enumerate(ids): games[P[i]["game"]].append(k)
    X = X0.copy(); bs = []
    for gi, (g, idx) in enumerate(sorted(games.items())):
        if len({pl[k]["team"] for k in idx}) < 2: continue
        Y, bb, c0, c1 = gfactor.apply(X0, pl, .22, seed=1000 * W + gi, idx=idx); X[:, idx] = Y[:, idx]; bs.append((c0, c1))
    pickle.dump({i: X[:, k] for k, i in enumerate(ids)}, open(f"{C}/gfmat_{W}.pkl", "wb")); print(W, "corr %.3f -> %.3f" % tuple(np.mean(bs, 0)), flush=True)
