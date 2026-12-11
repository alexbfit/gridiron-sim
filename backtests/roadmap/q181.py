"""Q181 (roadmap): which real-winner players are missing from our classic pool? T3-75 real-Milly lab (32 Sundays 2024-25), gen pools
seeds 7/11/13 (400 cands), kept 150 = k3 + 35%. Winners = the real 1st-place lineup plus the top-0.1% lineups (player-share weighted).
Per winner player: exposure in the 400 and the 150, position, projection rank within position, salary tier, pre-lock own, act.
Miss = 150 exposure < 1%. Buckets of misses; only a bucket with > 30% of misses that holds in 2024 and 2025 becomes a generation test."""
import os, sys, glob, pickle, collections, numpy as np, pandas as pd
B = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, B); sys.path.insert(0, os.path.join(B, "sabersim")); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths  # noqa
import ssload
from rmlib import select
rows = {r["contest_id"]: r for r in ssload.index()}; out = []
for f in sorted(glob.glob("/home/user/t375b/labs/lab_*.pkl")):
    lab = pickle.load(open(f, "rb")); cid = str(lab["cid"]); P = lab["P"]; keys = list(P); pos_ = {k: j for j, k in enumerate(keys)}
    X = np.stack([np.asarray(lab["X"][k]["ss"], np.float32) for k in keys])
    exp400, exp150 = collections.Counter(), collections.Counter(); ns = 0
    for g in sorted(glob.glob(f"/home/user/t375/pools/genlab_{cid}_*_400_avg.pkl")):
        L = [tuple(c) for c in pickle.load(open(g, "rb"))["cands"]]; Lj = np.array([[pos_[i] for i in c] for c in L]); T = sum(X[Lj[:, c]] for c in range(9)).T
        kept = select(L, T.mean(0) + 3 * T.std(0), 150); ns += 1
        for c in L: exp400.update(set(c))
        for j in kept: exp150.update(set(L[j]))
    if not ns: continue
    z = ssload.field(rows[cid]); top = z["P"][: max(1, int(.001 * len(z["P"])))]
    w = collections.Counter(); [w.update(set(int(i) for i in r)) for r in top]
    win1 = {int(i) for i in z["P"][0]}
    df = pd.DataFrame([dict(k=k, pos=P[k]["pos"], proj=P[k]["proj"], sal=P[k]["salary"], own=P[k]["own"]) for k in keys if P[k]["proj"] == P[k]["proj"]])
    df["prank"] = df.groupby("pos").proj.rank(ascending=False, method="first")
    pr = df.set_index("k")
    for k, c in w.items():
        if k not in P: continue
        out.append(dict(date=lab["date"], yr=lab["date"][:4], k=k, name=P[k]["name"], pos=P[k]["pos"], sal=P[k]["salary"], own=P[k]["own"], proj=P[k]["proj"],
                        act=P[k].get("act_fix", P[k]["act"]), prank=pr.prank.get(k, np.nan), wshare=c / len(top), win1=k in win1,
                        e400=exp400[k] / (400 * ns), e150=exp150[k] / (150 * ns)))
    print(lab["date"], cid, len(top), flush=True)
pd.DataFrame(out).to_pickle(os.path.join(os.path.dirname(os.path.abspath(__file__)), "q181.pkl"))
