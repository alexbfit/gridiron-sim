"""T3-138 (Q381): cash-game proxy. No cash rooms in the archive, so the cash line = the real Milly field's top-45% score
(double-up proxy; real cash fields are sharper, so this flatters us). Lineup = top-k by summed mean in each existing pool.
Means: ss / props / avg (2024-25 t375 labs), and avg with R105 shrink (WR/TE residual vs per-slate salary line x .5, 1.0).
Break-even for a double-up (1.8x) is a 55.6% cash rate. 2024 fit | 2025 hold."""
import os, sys, glob, pickle, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import C  # noqa
G = os.path.dirname(os.path.abspath(__file__)) + "/gen/lab"; out = []
def shrink(P, mean, k):
    m = dict(mean)
    for pos in ("WR", "TE"):
        ids = [i for i in P if P[i]["pos"] == pos and mean.get(i, 0) >= 3]
        if len(ids) < 8: continue
        x = np.array([P[i]["salary"] for i in ids], float); y = np.array([mean[i] for i in ids]); b = np.polyfit(x, y, 1)
        for i, xi, yi in zip(ids, x, y): m[i] = yi - k * (yi - np.polyval(b, xi))
    return m
for f in sorted(glob.glob("/home/user/t375labs/lab_*.pkl")):
    lab = pickle.load(open(f, "rb")); P = lab["P"]; cid = lab["cid"]; line = float(np.quantile(lab["pts"], float(os.environ.get("Q", .55)))); med = float(np.median(lab["pts"]))
    means = {"ss": {i: P[i]["proj"] or 0 for i in P}, "props": {i: (P[i]["props_mean"] if P[i].get("has_props") else P[i]["proj"]) or 0 for i in P},
             "avg": {i: float(np.mean(lab["X"][i]["avg"])) for i in P}}
    means["avg_s.5"] = shrink(P, means["avg"], .5); means["avg_s1"] = shrink(P, means["avg"], 1.0); means["ss_s.5"] = shrink(P, means["ss"], .5)
    for s_ in (7, 11, 13):
        g = f"{G}/genlab_{cid}_{s_}_400_avg.pkl"
        if not os.path.exists(g): continue
        L = [tuple(c) for c in pickle.load(open(g, "rb"))["cands"]]; A = np.array([sum(P[i]["act"] for i in c) for c in L])
        for V, m in means.items():
            T = np.array([sum(m.get(i, 0) for i in c) for c in L]); o = np.argsort(-T)
            out.append(dict(date=lab["date"], s=s_, V=V, a1=A[o[0]] - line, c1=A[o[0]] >= line, c5=(A[o[:5]] >= line).mean(), a5=(A[o[:5]] - line).mean(), med=A[o[0]] - med))
import pandas as pd
D = pd.DataFrame(out); D["yr"] = D.date.str[:4]
print(D.groupby(["yr", "V"]).agg(n=("c1", "size"), cash1=("c1", "mean"), cash5=("c5", "mean"), margin1=("a1", "mean"), margin5=("a5", "mean"), vs_median=("med", "mean")).round(3).to_string())
D.to_pickle(f"{C}/q381.pkl")
