"""Q120 helper: the week's stored classic matrix with main's shared game-pace factor (gfactor.apply) applied per game, at a target
opponent-offense correlation. Deterministic (game k uses seed 1000 + k over sorted game ids), cached to gen/gfmat_<W>_<tgt>.pkl."""
import os, pickle, numpy as np
from gfactor import apply
D = os.path.dirname(os.path.abspath(__file__)) + "/gen"
def corrected(W, target, P, M):
    f = f"{D}/gfmat_{W}_{int(round(target * 100))}.pkl"
    if os.path.exists(f): return pickle.load(open(f, "rb"))
    ids = list(M); X = np.stack([np.asarray(M[i], np.float32) for i in ids], 1); pl = [P[i] for i in ids]; out = X.copy(); info = []
    for k, g in enumerate(sorted({P[i]["game"] for i in ids})):
        idx = [j for j, i in enumerate(ids) if P[i]["game"] == g]
        if len({pl[j]["team"] for j in idx}) < 2: continue
        Y, b, c0, c1 = apply(X[:, idx], [pl[j] for j in idx], target=target, seed=1000 + k); out[:, idx] = Y; info.append((g, b, c0, c1))
    R = {i: out[:, j] for j, i in enumerate(ids)}; pickle.dump(R, open(f + ".tmp", "wb")); os.replace(f + ".tmp", f)
    print(f"gfmat wk{W} tgt {target}: mean b {np.mean([x[1] for x in info]):.3f}, corr {np.mean([x[2] for x in info]):.3f} -> {np.mean([x[3] for x in info]):.3f}", flush=True)
    return R
