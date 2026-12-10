"""Q516 (roadmap copy of track 3 q443.py): 3 independent 10k-draw sets per PA lab (keys t1,t2,t3), same SS ladders and T3-75 copula. Marginal interpolated from the lab 2k ladder (tail capped at its max). Was Q443: 2 extra independent ranking-draw sets per lab, from the same SS ladders and T3-75 copula.
Marginal = the lab's own X[i]['ss'] draws (= the ladder, rescaled to SS proj), read as an empirical quantile function; copula R rebuilt with
_t375cor.cor (rk = within team-position rank by mean, game = sorted teams), eigen-clipped as in t375_build. Seeds cid*7+1 / cid*7+2.
Writes draws_<cid>.npz with ss2, ss3 (2000 x n float32), aligned to list(lab['P']). argv: labdir outdir [kind filter]."""
import os, sys, glob, pickle, numpy as np
from scipy import stats
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from _t375cor import cor
LD, OD = sys.argv[1], sys.argv[2]; K = sys.argv[3] if len(sys.argv) > 3 else ""; os.makedirs(OD, exist_ok=True)
def one(f):
    lab = pickle.load(open(f, "rb")); cid = int(lab["cid"]); fn = f"{OD}/draws_{cid}.npz"
    if (K and str(cid) not in K.split(",")) or os.path.exists(fn): return None
    ids = list(lab["P"]); P = {i: dict(lab["P"][i]) for i in ids}; mu = {i: float(np.mean(lab["X"][i]["ss"])) for i in ids}
    for i in ids:
        p = P[i]; p["game"] = p.get("game") or "_".join(sorted([p["team"], p["opp"]]))
        p["rk"] = sum(1 for j in ids if P[j]["team"] == p["team"] and P[j]["pos"] == p["pos"] and mu[j] > mu[i])
    n = len(ids); R = np.eye(n)
    for a in range(n):
        for b in range(a + 1, n):
            if P[ids[a]]["game"] == P[ids[b]]["game"]: R[a, b] = R[b, a] = cor(P[ids[a]], P[ids[b]])
    w, V = np.linalg.eigh(R); R = V @ np.diag(np.clip(w, 1e-3, None)) @ V.T; dd = np.sqrt(np.diag(R)); R = R / dd[:, None] / dd[None, :]
    Lc = np.linalg.cholesky(R); S = [np.sort(np.asarray(lab["X"][i]["ss"], float)) for i in ids]; out = {}
    for k, tag in ((11, "t1"), (12, "t2"), (13, "t3")):
        rng = np.random.default_rng((cid * 7 + k) % 2**31); U = stats.norm.cdf(rng.standard_normal((10000, n)) @ Lc.T)
        g = np.arange(2000); out[tag] = np.stack([np.interp(U[:, c] * 1999, g, S[c]) for c in range(n)], 1).astype(np.float32)
    np.savez_compressed(fn + ".tmp.npz", ids=np.array(ids), **out); os.replace(fn + ".tmp.npz", fn); return fn
if __name__ == "__main__":
    fs = sorted(glob.glob(f"{LD}/lab_*.pkl"))
    with Pool(3) as p:
        for r in p.imap_unordered(one, fs):
            if r: print(r, flush=True)
