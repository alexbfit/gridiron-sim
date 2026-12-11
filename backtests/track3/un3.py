"""UN3: pick rules on the bigger 2024-25 pools (useed = union of avg pools at builder seeds 11/13/17, ~1,175 lineups, avg matrix).
Rules -> t3x4+8 20 (kept-50 with the 35% cap, then 3x4 + 8): k0..k4 (mean + k sd), p99 (99th pct of the lineup's draws), ptop
(share of draws where the lineup is in the pool's top 1%), and k3 on the single seed-11 pool as the live reference. Choose on 2024, read 2025."""
import os, sys, glob, pickle, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import tot, select  # noqa
GL = "/home/user/gridiron-sim/backtests/track3/gen/lab"; rows = []
for f in sorted(glob.glob("/home/user/t375labs/lab_*.pkl")):
    cid = os.path.basename(f)[4:-4]; l = pickle.load(open(f, "rb")); Pl = l["P"]; fp = np.sort(np.asarray(l["pts"])); N = len(fp)
    t01, t1, t10 = fp[::-1][max(int(N * .001) - 1, 0)], fp[::-1][int(N * .01) - 1], fp[::-1][9]
    ps = [f"{GL}/genlab_{cid}_{s}_400_avg.pkl" for s in (11, 13, 17)]
    if not all(os.path.exists(p) for p in ps): continue
    C = [[tuple(sorted(c)) for c in pickle.load(open(p, "rb"))["cands"]] for p in ps]; U = list(dict.fromkeys(C[0] + C[1] + C[2]))
    M = {i: np.asarray(l["X"][i]["avg"], float) for i in l["X"]}; A = lambda c: sum(Pl[i]["act"] or 0 for i in c)
    for nm, L in (("single", C[0]), ("union", U)):
        T = tot(L, M); mu, sd = T.mean(0), T.std(0); av = np.array([A(c) for c in L])
        sc = {f"k{k}": mu + k * sd for k in (0, 1, 2, 3, 4)}
        if nm == "union":
            sc["p99"] = np.percentile(T, 99, 0); thr = np.percentile(T, 99, axis=1, keepdims=True); sc["ptop"] = (T >= thr).mean(0) + 1e-6 * mu
        else: sc = {"k3": sc["k3"]}
        for r, s in sc.items():
            kk = select(L, s, 50); e = av[np.r_[np.repeat(np.asarray(kk[:3]), 4), np.asarray(kk[3:11])]]
            rows.append(dict(cid=cid, yr=str(l["date"])[:4], arm=f"{nm}:{r}", top01=int((e >= t01).sum()), top1=int((e >= t1).sum()), pct=float(np.mean(np.searchsorted(fp, e) / N)), best=float(e.max() - t10)))
    print(cid, flush=True)
D = pd.DataFrame(rows); D.to_pickle("/home/user/stk/un3.pkl")
print(D.groupby(["arm", "yr"])[["top01", "top1", "pct", "best"]].mean().round(3).unstack().to_string())
X = D.pivot_table(index="cid", columns="arm", values=["pct", "top1"])
for a in sorted(D.arm.unique()):
    if a == "single:k3": continue
    for m in ("pct", "top1"): d = X[m][a] - X[m]["single:k3"]; print(a, m, f"{d.mean():+.3f} (t {d.mean() / max(d.std(ddof=1), 1e-9) * np.sqrt(len(d)):.1f})", end="  ")
    print()
