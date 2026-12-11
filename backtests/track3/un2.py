"""UN2 (T3-176): 2024-25 hold-out of UN1. Per Milly: pools: a1 = the existing live avg pool (builder seed 11), a2/a3 at builder seed 7 (three independent sim draw sets, same law) and
useed = avg pools at builder seeds 11/13/17. Arms (each scored with the selecting matrix a1, a2, a3 in turn, averaged):
  single = the selector's own seed-7 pool; usim = union of the three seed-7 pools (different sim draws); useed = union of a1 seeds 7/11/13."""
import os, sys, glob, pickle, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import tot, select  # noqa
G = "/home/user/labu/gen/lab"; rows = []
for f in sorted(glob.glob("/home/user/labu/lab_*.pkl")):
    cid = os.path.basename(f)[4:-4]; l = pickle.load(open(f, "rb")); Pl = l["P"]; fp = np.sort(np.asarray(l["pts"])); N = len(fp)
    t01, t1, t10 = fp[::-1][max(int(N * .001) - 1, 0)], fp[::-1][int(N * .01) - 1], fp[::-1][9]
    pk = lambda m, s: f"{G}/genlab_{cid}_{s}_400_{m}_live.pkl"
    GL = "/home/user/gridiron-sim/backtests/track3/gen/lab"; av_ = lambda s: f"{GL}/genlab_{cid}_{s}_400_avg.pkl"
    need = [av_(11), pk("a2", 7), pk("a3", 7), av_(13), av_(17)]
    if not all(os.path.exists(p) for p in need): continue
    C = {p: [tuple(sorted(c)) for c in pickle.load(open(p, "rb"))["cands"]] for p in need}
    usim = list(dict.fromkeys(C[need[0]] + C[need[1]] + C[need[2]])); useed = list(dict.fromkeys(C[need[0]] + C[need[3]] + C[need[4]]))
    A = lambda c: sum(Pl[i]["act"] or 0 for i in c)
    for m, own in (("a1", need[0]), ("a2", need[1]), ("a3", need[2])):
        M = {i: l["X"][i][m] for i in l["X"]}
        for nm, L in (("single", C[own]), ("usim", usim), ("useed", useed)):
            T = tot(L, M); k3 = T.mean(0) + 3 * T.std(0); kk = select(L, k3, 50); av = np.array([A(c) for c in L]); e = av[np.r_[np.repeat(np.asarray(kk[:3]), 4), np.asarray(kk[3:11])]]
            rows.append(dict(cid=cid, yr=str(l["date"])[:4], sel=m, pool=nm, n=len(L), gap10=av.max() - t10, pool01=int((av >= t01).sum()), top01=int((e >= t01).sum()), top1=int((e >= t1).sum()), pct=float(np.mean(np.searchsorted(fp, e) / N))))
D = pd.DataFrame(rows); D.to_pickle("/home/user/stk/un2.pkl"); print("slates", D.cid.nunique())
print(D.groupby(["yr", "pool"])[["n", "gap10", "pool01", "top01", "top1", "pct"]].mean().round(3).to_string())
X = D.groupby(["cid", "yr", "pool"])[["top01", "top1", "pct", "gap10"]].mean().unstack()
for yr in ("2024", "2025", "all"):
    x = X if yr == "all" else X.xs(yr, level="yr", drop_level=False)
    for a in ("usim", "useed"):
        print(yr, a, " ".join(f"{m} {(x[m][a] - x[m]['single']).mean():+.3f} (t {(x[m][a] - x[m]['single']).mean() / max((x[m][a] - x[m]['single']).std(ddof=1), 1e-9) * np.sqrt(len(x)):.1f})" for m in ("pct", "gap10", "top1", "top01")))
    d = x["pct"]["usim"] - x["pct"]["useed"]; print(yr, "usim-useed pct", f"{d.mean():+.4f} (t {d.mean() / max(d.std(ddof=1), 1e-9) * np.sqrt(len(d)):.1f})")
