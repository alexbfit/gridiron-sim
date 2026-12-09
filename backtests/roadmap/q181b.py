"""Q181b: QB concentration in our classic pools (T3-75 lab). Per slate: QBs with >=1% / >=5% of the 150, top-QB share, and how the
150's QB shares relate to projection rank and to real pre-lock own; plus the winning QB's 150 share vs its own-rank."""
import os, sys, glob, pickle, collections, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from rmlib import select
R = []
for f in sorted(glob.glob("/home/user/t375b/labs/lab_*.pkl")):
    lab = pickle.load(open(f, "rb")); cid = str(lab["cid"]); P = lab["P"]; keys = list(P); pos_ = {k: j for j, k in enumerate(keys)}
    X = np.stack([np.asarray(lab["X"][k]["ss"], np.float32) for k in keys]); qbs = [k for k in keys if P[k]["pos"] == "QB" and P[k]["proj"] == P[k]["proj"]]
    pr = {k: r + 1 for r, k in enumerate(sorted(qbs, key=lambda k: -P[k]["proj"]))}; e = collections.Counter(); e4 = collections.Counter(); ns = 0
    for g in sorted(glob.glob(f"/home/user/t375/pools/genlab_{cid}_*_400_avg.pkl")):
        L = [tuple(c) for c in pickle.load(open(g, "rb"))["cands"]]; Lj = np.array([[pos_[i] for i in c] for c in L]); T = sum(X[Lj[:, c]] for c in range(9)).T
        kept = select(L, T.mean(0) + 3 * T.std(0), 150); ns += 1
        for j in kept: e[next(i for i in L[j] if P[i]["pos"] == "QB")] += 1 / 150
        for c in L: e4[next(i for i in c if P[i]["pos"] == "QB")] += 1 / 400
    if not ns: continue
    sh = sorted(((e[k] / ns, k) for k in qbs), reverse=True)
    top6 = [k for k in qbs if pr[k] <= 6]
    R.append(dict(date=lab["date"], nqb=len(qbs), q1=sum(s >= .01 for s, _ in sh), q5=sum(s >= .05 for s, _ in sh), top=sh[0][0], top_rank=pr[sh[0][1]],
                  top6_share=sum(e[k] / ns for k in top6), top6_400=sum(e4[k] / ns for k in top6),
                  own_top6=np.nansum([P[k]["own"] for k in top6]) / np.nansum([P[k]["own"] for k in qbs]),
                  corr_proj=pd.Series([e[k] for k in qbs]).corr(pd.Series([P[k]["proj"] for k in qbs]), method="spearman"),
                  corr_own=pd.Series([e[k] for k in qbs]).corr(pd.Series([P[k]["own"] for k in qbs]), method="spearman"),
                  val_top=P[sh[0][1]]["proj"] / P[sh[0][1]]["salary"] * 1000))
d = pd.DataFrame(R); pd.set_option("display.width", 200); print(d.round(3).to_string()); print(d.drop(columns="date").median().round(3))
