"""Q301 (researcher): t3x4+8 on a distilled-SS mean (T3-70 style) that needs no subscription. Per position OLS of the SS mean on
props_mean, has_props, salary ($K) [+ SS pre-lock own if argv 'own'], fit on 2024 lab Sundays, applied to 2024 and 2025.
Arms: dist and davg (50/50 props + dist); draws = ss draws rescaled to the new mean. live20 / t3x4+8 / top4x5 in $3 20-max rooms."""
import os, sys, glob, pickle, numpy as np, pandas as pd
from multiprocessing import Pool
from q279 import selc, board, prize, d
USE_OWN = len(sys.argv) > 1 and sys.argv[1] == "own"
I = np.arange(20); PL = {"live20": I, "t3x4+8": np.r_[np.tile(I[:3], 4), I[3:11]], "top4x5": np.tile(I[:4], 5)}
FILES = sorted(glob.glob("/home/user/t375b/labs/lab_*.pkl"))
def feats(p): own = p["own"] if p["own"] == p["own"] else 0.0; return [1, p["props_mean"], float(p["has_props"]), p["salary"] / 1000] + ([own] if USE_OWN else [])
tr = {}
for f in FILES:
    lab = pickle.load(open(f, "rb"))
    if not str(lab["date"]).startswith("2024"): continue
    for p in lab["P"].values(): tr.setdefault(p["pos"], []).append((feats(p), p["proj"]))
BETA = {pos: np.linalg.lstsq(np.array([x for x, _ in v]), np.array([y for _, y in v]), rcond=None)[0] for pos, v in tr.items()}
def job(f):
    lab = pickle.load(open(f, "rb")); cid = str(lab["cid"]); P = lab["P"]; keys = list(P); pos_ = {k: j for j, k in enumerate(keys)}; rows = []
    me = d[d.contest_id == cid]
    if not len(me): return rows
    rooms = d[(d.slate_id == me.slate_id.iloc[0]) & (d.max_per_user == 20) & (d.entry_fee == 3)]
    boards = [board(c) for c in rooms.contest_id]; boards = [b for b in boards if len(b[0]) >= 100]
    Xs = np.stack([np.asarray(lab["X"][k]["ss"], np.float32) for k in keys]); ss = np.array([max(P[k]["proj"], .1) for k in keys])
    dist = np.array([max(0.1, float(np.dot(feats(P[k]), BETA[P[k]["pos"]]))) for k in keys]); props = np.array([max(P[k]["props_mean"], .1) for k in keys])
    act = lambda i: (P[i].get("act_fix") if P[i].get("act_fix") is not None else P[i]["act"]) or 0
    act_v = np.array([act(k) for k in keys]); rows.append(dict(corr=1, yr=str(lab["date"])[:4], c_ss=np.corrcoef(ss, act_v)[0, 1], c_props=np.corrcoef(props, act_v)[0, 1], c_dist=np.corrcoef(dist, act_v)[0, 1], c_davg=np.corrcoef((dist + props) / 2, act_v)[0, 1]))
    for arm, m in (("dist", dist), ("davg", (dist + props) / 2)):
        X = Xs * (m / ss)[:, None]
        for s in (7, 11, 13, 17, 19):
            g = f"/home/user/t375p/pools/genlab_{cid}_{s}_400_avg.pkl"
            if not os.path.exists(g): continue
            L = [tuple(c) for c in pickle.load(open(g, "rb"))["cands"]]; Lj = np.array([[pos_[i] for i in c] for c in L])
            A = np.array([sum(act(i) for i in c) for c in L]); T = sum(X[Lj[:, c]] for c in range(9)).T; k3 = T.mean(0) + 3 * T.std(0)
            a = A[selc(L, k3, 50)[0:40:2]]
            for nm, ix in PL.items():
                for pts, pay in boards: rows.append(dict(yr=str(lab["date"])[:4], date=str(lab["date"]), seed=s, mean=arm, arm=nm, prize=prize(a[ix], pts, pay).sum(), cost=60.0))
    return rows
if __name__ == "__main__":
    rows = []
    with Pool(4) as p:
        for r in p.imap_unordered(job, FILES): rows += r
    df = pd.DataFrame(rows); cr = df[df.get("corr") == 1]; df = df[df.get("corr") != 1]; tag = "own" if USE_OWN else "noown"; df.to_pickle(f"/home/user/q182/q301_{tag}.pkl")
    print(tag, "player corr with actual (mean over slates):", cr.groupby("yr")[["c_ss", "c_props", "c_dist", "c_davg"]].mean().round(3).to_dict("index"))
    for (m, nm), g in df.groupby(["mean", "arm"]):
        print(f"{tag:5} {m:5} {nm:7} " + " | ".join(f"{y}: ROI {h.prize.sum()/h.cost.sum()-1:+.1%}" for y, h in g.groupby("yr")))
