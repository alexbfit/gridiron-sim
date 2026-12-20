"""Exact real-field lines (no prefilter) on every 5th draw; also keep a per-draw 'entries ahead' helper for the entered 20."""
import pickle, sys, os, numpy as np
from multiprocessing import Pool
import lib
STEP = 5
def run(a):
    W, sd = a; d = lib.load(W, sd); fl = d["fl"]; P = fl["P"]; n = len(P)
    Xs = np.ascontiguousarray(d["Xf"][:, ::STEP]); D = Xs.shape[1]
    r = pickle.load(open(f"real_{W}_{sd}.pkl", "rb")); T20 = r["T20"][:, ::STEP]; TK = r["TK"][:, ::STEP]
    ks = {a: (int(k) if k >= 1 else max(int(round(k * n)), 1)) for a, k in lib.KTH.items()}; kk = sorted(v - 1 for v in ks.values())
    ln = {a: np.empty(D, np.float32) for a in ks}; ahead20 = np.empty(T20.shape, np.int32); aheadK = np.empty(TK.shape, np.int32)
    for a0 in range(0, D, 50):
        S = Xs[:, a0:a0 + 50][P].sum(1); S.sort(axis=0)                   # ascending
        for nm, v in ks.items(): ln[nm][a0:a0 + 50] = S[n - v]
        for j in range(S.shape[1]):
            ahead20[:, a0 + j] = n - np.searchsorted(S[:, j], T20[:, a0 + j], side="right")
            aheadK[:, a0 + j] = n - np.searchsorted(S[:, j], TK[:, a0 + j], side="right")
    r.update(lines=ln, T20=T20, TK=TK, ahead20=ahead20, aheadK=aheadK)
    pickle.dump(r, open(f"real2_{W}_{sd}.pkl", "wb"))
    print(W, sd, n, {a: round(float(v.mean()), 1) for a, v in ln.items()}, flush=True)
if __name__ == "__main__":
    jobs = [(W, s) for W in range(3, 14) for s in (7, 11, 13)]
    with Pool(3) as p: p.map(run, jobs, chunksize=1)
