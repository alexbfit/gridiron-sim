"""Q229: classic analogue of Q222 on the t375 lab: k3 + 35% selection after dropping candidates whose SS projected mean is in the top
X% of the 400 (X 3 / 5 / 10), n 150 / 50 / 20, seeds 7/11/13; paired vs live on gap, top-5 mean, top-1% and top-0.1% hits, 2024 | 2025."""
import os, sys, glob, pickle, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from rmlib import select
R = []
for f in sorted(glob.glob("/home/user/t375b/labs/lab_*.pkl")):
    lab = pickle.load(open(f, "rb")); cid = str(lab["cid"]); P = lab["P"]; keys = list(P); pos_ = {k: j for j, k in enumerate(keys)}
    X = np.stack([np.asarray(lab["X"][k]["ss"], np.float32) for k in keys])
    for g in sorted(glob.glob(f"/home/user/t375/pools/genlab_{cid}_*_400_avg.pkl")):
        s = int(g.split("_")[-3]); L = [tuple(c) for c in pickle.load(open(g, "rb"))["cands"]]; Lj = np.array([[pos_[i] for i in c] for c in L]); T = sum(X[Lj[:, c]] for c in range(9)).T
        A = np.array([sum(P[i]["act"] for i in c) for c in L]); k3 = T.mean(0) + 3 * T.std(0); pr = T.mean(0).argsort().argsort() / len(L)
        for arm, cut in (("live", 1.01), ("skip3", .97), ("skip5", .95), ("skip10", .90)):
            sc = np.where(pr < cut, k3, k3 - 1e4)
            for N in (150, 50):
                kept = select(L, sc, N); sets = {N: A[kept]}
                if N == 50: sets[20] = A[kept[0:40:2]]
                for n, a in sets.items():
                    R.append(dict(date=lab["date"], yr=lab["date"][:4], s=s, arm=arm, n=n, gap=a.max() - lab["first"], top5=np.sort(a)[-5:].mean(), t1=int((a >= lab["top1"]).sum()), t01=int((a >= lab["top01"]).sum())))
d = pd.DataFrame(R); b = d[d.arm == "live"].set_index(["date", "s", "n"])
for arm in ("skip3", "skip5", "skip10"):
    x = d[d.arm == arm].set_index(["date", "s", "n"]).join(b, rsuffix="_b")
    for (n, y), v in x.groupby([x.index.get_level_values(2), "yr"]):
        out = []
        for m in ("gap", "top5", "t1", "t01"):
            dd = v[m] - v[m + "_b"]; out.append(f"{m} {dd.mean():+.2f} (t {dd.mean() / (dd.std(ddof=1) / np.sqrt(len(dd)) + 1e-9):+.1f})")
        print(f"{arm:6} n{n:3} {y}: " + "  ".join(out))
