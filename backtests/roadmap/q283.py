"""Q283: late inactives in the concentrated top 3. For each lab Sunday and seed, the top-3 k3 lineups (35% cap kept order):
count players with actual 0 (act_fix) and projection >= 5 (likely inactive / DNP), and DST excluded. Uses q279 machinery."""
import os, glob, pickle, numpy as np, pandas as pd
from q279 import selc
rows = []
for f in sorted(glob.glob("/home/user/t375b/labs/lab_*.pkl")):
    lab = pickle.load(open(f, "rb")); cid = str(lab["cid"]); P = lab["P"]; keys = list(P); pos_ = {k: j for j, k in enumerate(keys)}
    X = np.stack([np.asarray(lab["X"][k]["ss"], np.float32) for k in keys])
    act = lambda i: (P[i].get("act_fix") if P[i].get("act_fix") is not None else P[i]["act"]) or 0
    for s in (7, 11, 13):
        g = f"/home/user/t375p/pools/genlab_{cid}_{s}_400_avg.pkl"
        if not os.path.exists(g): continue
        L = [tuple(c) for c in pickle.load(open(g, "rb"))["cands"]]; Lj = np.array([[pos_[i] for i in c] for c in L])
        T = sum(X[Lj[:, c]] for c in range(9)).T; k3 = T.mean(0) + 3 * T.std(0); kept = selc(L, k3, 50)[0:40:2]
        for r, j in enumerate(kept[:3]):
            z = [i for i in L[j] if act(i) == 0 and X[pos_[i]].mean() >= 5 and P[i].get("pos") not in ("DST", "D")]
            rows.append(dict(date=str(lab["date"]), seed=s, rank=r, nzero=len(z), who=";".join(str(P[i].get("name", i)) for i in z)))
df = pd.DataFrame(rows); print("lineups", len(df), "with a 0-pt player proj>=5:", (df.nzero > 0).mean().round(3))
print("Sundays where any top-3 lineup (any seed) has one:", df.groupby("date").nzero.max().gt(0).mean().round(3), "of", df.date.nunique())
print(df[df.nzero > 0].drop_duplicates(["date", "who"]).to_string())
print("sample P keys:", list(next(iter(P.values())).keys()))
