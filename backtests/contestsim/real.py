"""Cache the real field's per-draw lines and the entered 20 for each week-seed."""
import pickle, sys, os, numpy as np
from multiprocessing import Pool
import lib
def run(a):
    W, sd = a; d = lib.load(W, sd); fl = d["fl"]
    ln, st = lib.lines(d["Xf"], fl["P"], fl["entries"])
    T20, R20, L20, TK, RK = lib.entered(d, sd)
    pts = np.sort(fl["pts"])[::-1]; n = len(pts)
    real = {a: float(pts[(int(k) if k >= 1 else max(int(round(k * n)), 1)) - 1]) for a, k in lib.KTH.items()}
    pickle.dump(dict(W=W, sd=sd, n=n, lines=ln, st=st, T20=T20, R20=R20, L20=L20, TK=TK, RK=RK, real=real), open(f"real_{W}_{sd}.pkl", "wb"))
    print(W, sd, n, st, {a: round(float(v.mean()), 1) for a, v in ln.items()}, real, flush=True)
if __name__ == "__main__":
    jobs = [(W, s) for W in range(3, 14) for s in (7, 11, 13)]
    with Pool(3) as p: p.map(run, jobs, chunksize=1)
