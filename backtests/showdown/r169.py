"""Round 169 (Q372, labs): Showdown covariance shuffles on the 12/3 and 12/7 (as-of re-sim, base_asof) real fields. Modes full/indep/team/qbstack
(keep marginals, permute draw rows), near97 u1, cap none / 5, full 10k + 4 blocks of 2.5k. Top-1% / top-0.1% picks, best, 2nd."""
import os, sys, gzip, io
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import replay, rules as R
from select_lab import pick
from near28 import near_multi
def shuf(X, mode, tm, pos, rng):
    if mode == "full": return X
    Y = X.copy(); D = len(X); teams = sorted(set(tm))
    if mode == "indep":
        for j in range(Y.shape[1]): Y[:, j] = X[rng.permutation(D), j]
    elif mode == "team":
        for t in teams[1:]: c = np.where(tm == t)[0]; Y[:, c] = X[rng.permutation(D)][:, c]
    elif mode == "qbstack":
        for t in teams:
            c = np.where((tm == t) & np.isin(pos, ["QB", "WR", "TE"]))[0]; Y[:, c] = X[rng.permutation(D)][:, c]
            for j in np.where((tm == t) & ~np.isin(pos, ["QB", "WR", "TE"]))[0]: Y[:, j] = X[rng.permutation(D), j]
    return Y
for tag in ("2026-12-03", "2026-12-07"):
    z = R.load(tag); pl, X = replay.load_inputs(tag); mc = z["model_copies"]; N = len(z["fpts"])
    if tag == "2026-12-07":
        X = np.load(io.BytesIO(gzip.decompress(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "packed", "resim", "sd", tag, "base_asof", "X.npy.gz"), "rb").read())))[:10000].astype(np.float32)
    tm = np.array([p["team"] for p in pl]); pos = np.array([p["pos"] for p in pl])
    for mode in ("full", "indep", "team", "qbstack"):
        for c in (None, 5):
            agg = []
            for bi, XX in enumerate([X] + [X[k * 2500:(k + 1) * 2500] for k in range(4)]):
                Y = shuf(XX, mode, tm, pos, np.random.default_rng(31 + bi))
                nr, _ = near_multi(Y, z["L"], fracs=(.97,)); on = np.lexsort((-z["mean"], -nr[.97].astype(float)))
                p = np.asarray(pick(on, z, None, 150, min_uniq=1, mask=None if c is None else mc <= c)); r = np.sort(z["rank"][p])
                agg.append((int((r <= .01 * N).sum()), int((r <= .001 * N).sum()), int(r[0]), int(r[1])))
            A = np.array(agg)
            print(f"{tag} {mode:8} cap {str(c):4} top1% {A[:,0].tolist()} mean {A[:,0].mean():.1f} | top0.1% {A[:,1].tolist()} | best {A[:,2].tolist()} | 2nd {A[:,3].tolist()}", flush=True)
