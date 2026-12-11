"""Q223 (roadmap): where do our classic top-1% hits come from? t375 lab, 32 Sundays 2024-25, seeds 7/11/13, kept 150 (k3 + 35%).
Per lineup: stack size (QB teammates), bring-back (opponent of QB's team present), max players from one game, salary left, SS own sum,
k3 rank in the 150, and hits (top 1% / top 0.1% of the real Milly). Hit rate per bucket relative to the 150's own rate, by year."""
import os, sys, glob, pickle, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from rmlib import select
R = []
for f in sorted(glob.glob("/home/user/t375b/labs/lab_*.pkl")):
    lab = pickle.load(open(f, "rb")); cid = str(lab["cid"]); P = lab["P"]; keys = list(P); pos_ = {k: j for j, k in enumerate(keys)}
    X = np.stack([np.asarray(lab["X"][k]["ss"], np.float32) for k in keys])
    for g in sorted(glob.glob(f"/home/user/t375/pools/genlab_{cid}_*_400_avg.pkl")):
        s = int(g.split("_")[-3]); L = [tuple(c) for c in pickle.load(open(g, "rb"))["cands"]]; Lj = np.array([[pos_[i] for i in c] for c in L]); T = sum(X[Lj[:, c]] for c in range(9)).T
        kept = select(L, T.mean(0) + 3 * T.std(0), 150)
        for r, j in enumerate(kept):
            c = L[j]; qb = next(i for i in c if P[i]["pos"] == "QB"); t = P[qb]["team"]; o = P[qb]["opp"]
            gm = pd.Series([P[i]["game"] for i in c]).value_counts()
            a = sum(P[i]["act"] for i in c)
            R.append(dict(yr=lab["date"][:4], date=lab["date"], seed=s, rank=r, stack=sum(P[i]["team"] == t and P[i]["pos"] in ("WR", "TE", "RB") for i in c),
                          bb=int(sum(P[i]["team"] == o and P[i]["pos"] != "DST" for i in c)), gmax=int(gm.iloc[0]), sal_left=50000 - sum(P[i]["salary"] for i in c),
                          own=sum((P[i]["own"] if P[i]["own"] == P[i]["own"] else 0) for i in c), t1=a >= lab["top1"], t01=a >= lab["top01"]))
    print(lab["date"], flush=True)
d = pd.DataFrame(R) if R else pd.read_pickle("q223.pkl"); d.to_pickle("q223.pkl")
d["k3rank"] = pd.cut(d["rank"], [-1, 19, 49, 99, 149], labels=["1-20", "21-50", "51-100", "101-150"])
d["stk"] = d["stack"].clip(upper=3).astype(str); d["bbk"] = d.bb.clip(upper=2).astype(str); d["gm"] = d.gmax.clip(upper=6).astype(str)
d["sal"] = pd.cut(d.sal_left, [-1, 0, 300, 800, 5000], labels=["0", "100-300", "400-800", "900+"])
d["ownq"] = d.groupby("date").own.transform(lambda x: pd.qcut(x.rank(method="first"), 4, labels=["q1 low", "q2", "q3", "q4 high"]))
base = d.groupby("yr").t1.mean(); print("\nbase top-1% rate per lineup:", base.round(4).to_dict(), " top-0.1%:", d.groupby("yr").t01.mean().round(4).to_dict())
pd.set_option("display.width", 200)
for col in ("k3rank", "stk", "bbk", "gm", "sal", "ownq"):
    t = d.groupby([col, "yr"], observed=True).agg(n=("t1", "size"), t1=("t1", "mean"), t01=("t01", "mean")).unstack("yr")
    for y in base.index: t[("rel", y)] = t[("t1", y)] / base[y]
    print(f"\n{col}\n{t.round(3).to_string()}")
