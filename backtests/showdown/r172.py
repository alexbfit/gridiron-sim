"""Round 172 (Q383 labs): empirical role copula (q383_U.npy, nflverse 2020-23) vs the lab's own draws on the 12/3 and 12/7 (as-of) real fields. near97 u1, cap none / 5, full 10k + 4 blocks. Re-draw control: 'orig' rank-reordered by an independent re-copula of itself is not possible, so 'emp' is read against full and indep (r169)."""
import os, sys, gzip, io
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
import numpy as np
from scipy.stats import norm as NORM
import replay, rules as R
from select_lab import pick
from near28 import near_multi
U = np.load(os.path.join(paths.cache("showdown"), "q383_U.npy")); RL = ["QB", "RB1", "RB2", "WR1", "WR2", "WR3", "TE1", "TE2", "K", "DST"]
def emp(X, pl, rng):
    D, n = X.shape; tm = np.array([p["team"] for p in pl]); pos = np.array([p["pos"] for p in pl]); pj = X.mean(0)
    tt = sorted(set(tm), key=lambda t: -pj[tm == t].sum()); slot = -np.ones(n, int)
    for ti, t in enumerate(tt):
        for P, rr in (("QB", ["QB"]), ("RB", ["RB1", "RB2"]), ("WR", ["WR1", "WR2", "WR3"]), ("TE", ["TE1", "TE2"]), ("K", ["K"]), ("DST", ["DST"])):
            js = sorted(np.where((tm == t) & (pos == P))[0], key=lambda j: -pj[j])
            for r_, j in zip(rr, js): slot[j] = 10 * ti + RL.index(r_)
    Ur = U[rng.integers(0, len(U), D)]; Uj = rng.random((D, n))
    for j in range(n):
        if slot[j] >= 0: c = Ur[:, slot[j]]; Uj[:, j] = np.where(np.isnan(c), Uj[:, j], c)
    zz = 0.988 * NORM.ppf(np.clip(Uj, 1e-6, 1 - 1e-6)) + 0.15 * rng.standard_normal((D, n)); rk = np.argsort(np.argsort(zz, axis=0), axis=0)
    return np.take_along_axis(np.sort(X, axis=0), rk, axis=0)
for tag in ("2026-12-03", "2026-12-07"):
    z = R.load(tag); pl, X = replay.load_inputs(tag); mc = z["model_copies"]; N = len(z["fpts"])
    if tag == "2026-12-07": X = np.load(io.BytesIO(gzip.decompress(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "packed/resim/sd", tag, "base_asof/X.npy.gz"), "rb").read())))[:10000].astype(np.float32)
    print(tag, "positions", sorted(set(p["pos"] for p in pl)), flush=True)
    for c in (None, 5):
        agg = []
        for bi, XX in enumerate([X] + [X[k * 2500:(k + 1) * 2500] for k in range(4)]):
            Y = emp(XX, pl, np.random.default_rng(41 + bi)); nr, _ = near_multi(Y, z["L"], fracs=(.97,)); on = np.lexsort((-z["mean"], -nr[.97].astype(float)))
            p = np.asarray(pick(on, z, None, 150, min_uniq=1, mask=None if c is None else mc <= c)); r = np.sort(z["rank"][p])
            agg.append((int((r <= .01 * N).sum()), int((r <= .001 * N).sum()), int(r[0]), int(r[1])))
        A = np.array(agg); print(f"{tag} emp cap {str(c):4} top1% {A[:,0].tolist()} mean {A[:,0].mean():.1f} | top0.1% {A[:,1].tolist()} | best {A[:,2].tolist()}", flush=True)
