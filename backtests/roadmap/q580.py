"""Q580: hybrid 20 = k3 top N (N 3/5/8, the k3 distinct order) then a g1.0 cover of the draws those N leave uncovered. vs g1.0, q4, k3d20.
Lab: q563 frame (props, 10k t1-t3, 24 PA slates x 5 seeds, select on one set). Live: 2026 wk 4-13 as q563e (as-of 10k re-sims s7/s11/s13)."""
import os, sys, glob, pickle, numpy as np, pandas as pd
import q563
from q279 import selc
def greedy_from(H, base, init, n=20):
    cov = H[:, init].any(1) if len(init) else np.zeros(H.shape[0], bool); out = list(init)
    while len(out) < n:
        g = (H & ~cov[:, None]).sum(0).astype(float) + 1e-6 * base; g[out] = -1
        j = int(np.argmax(g)); out.append(j); cov |= H[:, j]
    return np.array(out)
_orig = q563.arms_for
def arms_for(L, T, P):
    A = _orig(L, T, P); A.pop("c3", None); A.pop("c4", None)
    m, sd = T.mean(0), T.std(0); k3 = m + 3 * sd; H = T >= T.max(1).mean(); kd = A["k3d20"]
    for N in (3, 5, 8): A[f"h{N}"] = greedy_from(H, k3, list(kd[:N]))
    return A
q563.arms_for = arms_for
if __name__ == "__main__":
    if os.environ.get("MODE") == "lab":
        from multiprocessing import Pool
        rows = []
        with Pool(4) as p:
            for r in p.imap_unordered(q563.job, sorted(glob.glob("/home/user/t375b/labs/lab_*.pkl"))): rows += r
        pd.DataFrame(rows).to_pickle("/home/user/q182/q580.pkl"); print("rows", len(rows))
    else:
        sys.modules["q563"] = q563; import runpy
        src = open("q563e.py").read().replace('/home/user/q182/q563e.pkl', '/home/user/q182/q580e.pkl').replace('ar.pop("c3"); ar.pop("c4")', 'pass').replace('for a in ("g1.0", "q3", "q4"):', 'for a in ("g1.0", "q3", "q4", "h3", "h5", "h8"):')
        exec(compile(src, "q563e_q580", "exec"), {"__name__": "__main__"})
