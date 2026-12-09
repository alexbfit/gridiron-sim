"""T3-139 (Q380): 1 and 3 entries. No SE / 3-max boards in the archive (only Milly, Play-Action, mini-MAX), so score our picks
against the real Milly field of each t375 lab Sunday (32, 2024 fit | 2025 hold), genlab pools seeds 7/11/13 on 'avg' draws.
Rules: k1..k4 (mean + k sd), top mean (k0), p97 of the lineup total. Metrics: field percentile of the pick, top-1% / top-10% hit rates."""
import os, sys, glob, pickle, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import tot, C  # noqa
G = os.path.dirname(os.path.abspath(__file__)) + "/gen/lab"; out = []
for f in sorted(glob.glob("/home/user/t375labs/lab_*.pkl")):
    lab = pickle.load(open(f, "rb")); P = lab["P"]; cid = lab["cid"]; fp = np.sort(np.asarray(lab["pts"]))
    t10 = np.quantile(fp, .90); M = {i: np.asarray(lab["X"][i]["avg"], float) for i in P}
    for s_ in (7, 11, 13):
        g = f"{G}/genlab_{cid}_{s_}_400_avg.pkl"
        if not os.path.exists(g): continue
        L = [tuple(c) for c in pickle.load(open(g, "rb"))["cands"]]; A = np.array([sum(P[i]["act"] for i in c) for c in L])
        T = tot(L, M); mu, sd = T.mean(0), T.std(0); p97 = np.quantile(T, .97, axis=0)
        rules = {f"k{k}": mu + k * sd for k in (0, 1, 2, 3, 4)}; rules["p97"] = p97
        for V, sc in rules.items():
            o = np.argsort(-sc)
            for n in (1, 3):
                a = A[o[:n]]; pct = np.searchsorted(fp, a) / len(fp)
                out.append(dict(yr=lab["date"][:4], date=lab["date"], s=s_, V=V, n=n, pct=pct.mean(), top1=(a >= lab["top1"]).mean(), top10=(a >= t10).mean(), top01=(a >= lab["top01"]).mean(), best_pct=pct.max()))
D = pd.DataFrame(out)
print(D.groupby(["n", "yr", "V"]).agg(cells=("pct", "size"), pct=("pct", "mean"), best=("best_pct", "mean"), top10=("top10", "mean"), top1=("top1", "mean"), top01=("top01", "mean")).round(3).to_string())
D.to_pickle(f"{C}/q380.pkl")
