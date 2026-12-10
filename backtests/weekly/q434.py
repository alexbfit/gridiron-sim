"""Q434 (main, Milly-board version): our t3x4+8 / n150 edge by main-slate size on the 32 t375 Sundays (2024-25), seeds 7/11,
k3 on 'avg' and 'props' draws. Metric: mean field percentile (Q424) and top-1% hits, against the real Milly board."""
import pickle, glob, numpy as np, pandas as pd
res = []
for f in sorted(glob.glob("/mnt/project-files/research/t375/labs/lab_*.pkl")):
    L = pickle.load(open(f, "rb")); P = L["P"]; ng = len({p["game"] for p in P.values()})
    asc = np.sort(L["pts"]); n = len(asc)
    for seed in (7, 11):
        try: C = pickle.load(open(f"/mnt/project-files/research/t375/pools/genlab_{L['cid']}_{seed}_400_avg.pkl", "rb"))["cands"]
        except FileNotFoundError: continue
        C = list({tuple(sorted(c)) for c in C})
        act = np.array([sum(P[i]["act"] for i in c) for c in C])
        for key in ("avg", "props"):
            tot = [sum(np.asarray(L["X"][i][key], float) for i in c) for c in C]
            o = np.argsort(-np.array([t.mean() + 3 * t.std() for t in tot])); a = act[o]
            for nm, v in (("t3x4+8", np.r_[np.repeat(a[:3], 4), a[3:11]]), ("n150", a[:150])):
                pct = np.searchsorted(asc, v) / n
                res.append(dict(yr=int(L["date"][:4]), cid=L["cid"], ng=ng, seed=seed, key=key, set=nm, pct=pct.mean(), top1=(v >= L["top1"]).mean()))
r = pd.DataFrame(res); r["bucket"] = pd.cut(r.ng, [0, 10, 12, 99], labels=["<=10", "11-12", "13+"])
r.to_pickle("/home/user/q434.pkl")
print(r.groupby(["yr", "bucket"], observed=True).cid.nunique().unstack())
print(r.pivot_table(index=["key", "set", "yr"], columns="bucket", values=["pct", "top1"], observed=True).round(3))
