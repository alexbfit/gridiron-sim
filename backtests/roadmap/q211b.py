"""Q211b: selection-level QB restriction on the t375 lab. Arms: base k3 + 35%; QB in top-6 / top-10 by draw mean (filter, then k3; fill
from the rest if short); soft: k3 + b x sd_lineup x 1[QB top-6], b .5. n 150 / 50 / 20 (kept[0:40:2] of 50). Gap to 1st, top-0.1% and
top-1% hits, 2024 | 2025, seeds 7/11/13."""
import os, sys, glob, pickle, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from rmlib import select
R = []
for f in sorted(glob.glob("/home/user/t375b/labs/lab_*.pkl")):
    lab = pickle.load(open(f, "rb")); cid = str(lab["cid"]); P = lab["P"]; keys = list(P); pos_ = {k: j for j, k in enumerate(keys)}
    X = np.stack([np.asarray(lab["X"][k]["ss"], np.float32) for k in keys]); mean = {k: float(np.mean(lab["X"][k].get("avg", lab["X"][k]["ss"]))) for k in keys}
    qbs = sorted([k for k in keys if P[k]["pos"] == "QB"], key=lambda k: -mean[k]); rk = {k: r + 1 for r, k in enumerate(qbs)}
    for g in sorted(glob.glob(f"/home/user/t375/pools/genlab_{cid}_*_400_avg.pkl")):
        s = int(g.split("_")[-3]); L = [tuple(c) for c in pickle.load(open(g, "rb"))["cands"]]; Lj = np.array([[pos_[i] for i in c] for c in L]); T = sum(X[Lj[:, c]] for c in range(9)).T
        A = np.array([sum(P[i]["act"] for i in c) for c in L]); k3 = T.mean(0) + 3 * T.std(0); qr = np.array([rk[next(i for i in c if P[i]["pos"] == "QB")] for c in L])
        arms = {"base": k3, "top6": k3 + 1e4 * (qr <= 6), "top10": k3 + 1e4 * (qr <= 10), "soft.5": k3 + .5 * T.std(0) * (qr <= 6), "top3": k3 + 1e4 * (qr <= 3)}
        for a, sc in arms.items():
            for N in (150, 50):
                kept = select(L, sc, N); sets = {N: A[kept]}
                if N == 50: sets[20] = A[kept[0:40:2]]
                for n_, x in sets.items():
                    R.append(dict(date=lab["date"], yr=lab["date"][:4], seed=s, arm=a, n=n_, gap=x.max() - lab["first"], t01=int((x >= lab["top01"]).sum()), t1=int((x >= lab["top1"]).sum())))
    print(lab["date"], flush=True)
d = pd.DataFrame(R); pd.set_option("display.width", 200)
t = d.groupby(["n", "arm", "yr"]).agg(gap=("gap", "mean"), t01=("t01", "sum"), t1=("t1", "sum")).unstack("yr").round(2); print(t.to_string())
b = d[d.arm == "base"].set_index(["date", "seed", "n"]).gap
for a in ("top3", "top6", "top10", "soft.5"):
    x = d[d.arm == a].set_index(["date", "seed", "n"]).gap - b
    for n in (150, 50, 20):
        for y in ("2024", "2025"):
            v = x[(x.index.get_level_values(2) == n) & (x.index.get_level_values(0).str[:4] == y)]
            print(f"{a:7} n{n:3} {y}: gap diff {v.mean():+.2f} (t {v.mean() / (v.std() / np.sqrt(len(v))):+.1f})")
