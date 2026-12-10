"""LR1: how much could a post-inactives re-build matter? On the PR-41 f100 2026 pools (3 sims), share of the entered 20 (t3x4+8) that hold a
player who didn't play (no nflverse stats row; DST/K excluded) and the points lost; the late-swap baseline already replaces those."""
import sys, pickle, numpy as np, pandas as pd
sys.path.insert(0, "/home/user/gridiron-sim/backtests/track3"); sys.path.insert(0, "/home/user/gridiron-sim/jobs"); from t3lib import tot, select  # noqa
from common import norm_name  # noqa
ST = pd.read_pickle("/home/user/stk/st.pkl"); ST = ST[ST.season == 2026]; played = ST.groupby("week").key.apply(set).to_dict()
rows = []
for W in range(3, 14):
    for sd in ("s7", "s11", "s13"):
        l = pickle.load(open(f"/home/user/lab26_{sd}/lab_{W}.pkl", "rb")); Pl = l["P"]; M = {i: l["X"][i]["f100"] for i in l["X"]}
        L = pickle.load(open(f"/home/user/lab26_{sd}/gen/lab/genlab_{W}_7_400_f100_live.pkl", "rb"))["cands"]; T = tot(L, M); k3 = T.mean(0) + 3 * T.std(0); kk = select(L, k3, 50)
        ix = list(np.repeat(np.asarray(kk[:3]), 4)) + list(kk[3:11])
        out = lambda i: Pl[i]["pos"] in ("QB", "RB", "WR", "TE") and norm_name(Pl[i]["name"]) not in played.get(W, set())
        bad = [j for j in ix if any(out(i) for i in L[j])]; pb = sum(1 for j in range(len(L)) if any(out(i) for i in L[j])) / len(L)
        rows.append(dict(W=W, sd=sd, ent_bad=len(bad), pool_bad=pb, lost=sum(float(np.mean(M[i])) for j in bad for i in L[j] if out(i))))
D = pd.DataFrame(rows); print(D.groupby("W")[["ent_bad", "pool_bad", "lost"]].mean().round(2).to_string()); print(D[["ent_bad", "pool_bad", "lost"]].mean().round(3).to_dict())
