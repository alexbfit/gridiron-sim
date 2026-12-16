"""Q642: wind haircut (QB/WR/TE x (1 - .012 (wind - 9)) at near-lock forecast wind >= 10) in pool gen AND selection vs props, 2026 wk 4-13 main,
real PA boards (wk 4-9 archive, wk 10-13 Alex's standings), t3x4+8 (k3), seeds 7/11 x 3 draw sets, copies via prize() ties."""
import os, glob, pickle, json, gzip, numpy as np, pandas as pd
from multiprocessing import Pool
from q279 import selc, prize
from q424 import pct
I = np.arange(20); T38 = np.r_[np.tile(I[:3], 4), I[3:11]]; F = "/home/user/gridiron-sim/backtests/fields"
LB = {4: 196151358, 5: 196403753, 6: 196888339, 7: 196905288, 8: 197220774, 9: 197411850}
def board(w):
    if w in LB: L = json.load(gzip.open(f"/home/user/lb/leaderboards/nfl/contest_{LB[w]}.json.gz"))["lineups"]; v = [r["points"] or 0 for r in L]; pay = [r.get("payout") or 0 for r in L]
    else:
        d = pd.read_csv(f"{F}/DK-2026-{w}-main_playaction_standings.csv.gz"); v = d.Points.dropna().values; pay = None
    pts = np.sort(np.asarray(v, float))[::-1]
    if pay is None:   # standings export has no payouts: use the wk 9 archive PA payout ladder scaled by field size
        L9 = json.load(gzip.open(f"/home/user/lb/leaderboards/nfl/contest_{LB[9]}.json.gz"))["lineups"]; p9 = np.sort([float(r.get("payout") or 0) for r in L9])[::-1]
        idx = np.minimum((np.arange(len(pts)) * len(p9) / len(pts)).astype(int), len(p9) - 1); pay = p9[idx]
    return pts, np.sort(np.asarray(pay, float))[::-1]
def job(f):
    lab = pickle.load(open(f, "rb")); rows = []
    if lab.get("kind") != "Main 2026" or lab["W"] < 4: return rows
    cid = lab["cid"]; P = lab["P"]; keys = list(P); pos_ = {k: j for j, k in enumerate(keys)}; A0 = np.array([P[k]["act"] for k in keys]); hc = lab["hc"]
    windy = {P[k]["team"] for k in keys if P[k]["hc"] < 1}
    pts, pay = board(lab["W"]); n = len(pts); z = np.load(f"/home/user/q642/draws/draws_{cid}.npz")
    for s in (7, 11):
        for arm in ("pp", "ppw"):
            g = f"/home/user/labx/gen/lab/genlab_{cid}_{s}_400_{arm}.pkl"
            if not os.path.exists(g): continue
            L = [tuple(c) for c in pickle.load(open(g, "rb"))["cands"]]; Lj = np.array([[pos_[i] for i in c] for c in L]); A = A0[Lj].sum(1)
            for dn in ("t1", "t2", "t3"):
                X = z[dn] * (hc[None, :] if arm == "ppw" else 1.0); T = X[:, Lj].sum(2); k3 = T.mean(0) + 3 * T.std(0)
                ix = np.array(selc(L, k3, 50))[T38]; a = A[ix]; pz = prize(a, pts, pay)
                qbw = np.mean([any(P[i]["pos"] == "QB" and P[i]["team"] in windy for i in L[j]) for j in ix]); anyw = np.mean([any(P[i]["team"] in windy and P[i]["pos"] != "DST" for i in L[j]) for j in ix])
                rows.append(dict(W=lab["W"], seed=s, arm=arm, draw=dn, n=n, prize=pz.sum(), s500=pz[pz >= 500].sum(), top10=int((a >= pts[9]).sum()), t01=int((a >= pts[max(int(.001 * n) - 1, 0)]).sum()),
                                 t1=int((a >= pts[max(int(.01 * n) - 1, 0)]).sum()), best=float(a.max() - pts[9]), mp=float(pct(a, pts).mean()), qbwind=qbw, anywind=anyw, nwindy=len(windy)))
    return rows
if __name__ == "__main__":
    rows = []
    with Pool(2) as p:
        for r in p.imap_unordered(job, sorted(glob.glob("/home/user/labx/lab_*.pkl"))): rows += r
    os.makedirs("/mnt/project-files/research/q642", exist_ok=True); D = pd.DataFrame(rows); D.to_pickle("/mnt/project-files/research/q642/q642_2026.pkl"); print("rows", len(D))
