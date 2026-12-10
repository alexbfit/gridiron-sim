"""Q499 + Q500 on the 10k-draw PA lab (q523b frame: t375b labs, avg pools, draws_b t1-t3, props means, k3 + .35 cap kept 50).
Q499 copy depth plans over the k3 kept 50: t3x4+8, 1x8+2-3x2+8, t2x6+8, t5x2+10, distinct 20.
Q500 GT tie-break: among the k3 top 10, the 3 with the lowest projected field ownership (sum of log own over the 9 players)
become #1-#3 of t3x4+8; the tail is the next 8 by k3. Own sources: H2 (jobs/ownership.py, on props means) and the lab's SS own.
Per row: draw-based P(any entry > real 10th), E[top-10 $] (sim totals graded vs the real top board, ties split), actual
top-10 $, actual solo top-10 (no real entry at our score), prize, field pct, max - 10th."""
import os, sys, glob, pickle, numpy as np, pandas as pd
from multiprocessing import Pool
from q279 import selc, board, prize, d
from q424 import pct
sys.path.insert(0, "/home/user/gridiron-sim/jobs"); import ownership as OW
SEEDS = [int(x) for x in (sys.argv[1] if len(sys.argv) > 1 else "7,11,13").split(",")]
r_ = np.arange
PLANS = {"t3x4+8": np.r_[np.tile(r_(3), 4), r_(3, 11)], "1x8+2x2+8": np.r_[[0] * 8, [1, 2] * 2, r_(3, 11)],
         "t2x6+8": np.r_[np.tile(r_(2), 6), r_(2, 10)], "t5x2+10": np.r_[np.tile(r_(5), 2), r_(5, 15)], "dist20": r_(20)}
def h2(P, keys, ppm):
    lo = np.full(len(keys), np.nan)
    for pos, slots in OW.SLOTS.items():
        j = np.array([k for k, i in enumerate(keys) if P[i]["pos"] == pos and ppm[k] > 0 and (P[i]["salary"] or 0) > 0])
        if not len(j): continue
        pr = ppm[j]; val = pr / (np.array([P[keys[k]]["salary"] for k in j]) / 1000); z = lambda a: (a - a.mean()) / (a.std() or 1)
        a, b = OW.H2[pos]; w = np.exp(a * z(val) + b * z(pr)); lo[j] = np.minimum(OW.CAP, 100 * slots * w / w.sum())
    return lo
def top10_ev(Tix, pts, pay):
    hit = Tix.max(1) > pts[9]; p10 = np.r_[pay[:10], np.zeros(200)][:200]; ev = 0.0
    for row in Tix[hit]: ev += prize(row, pts[:200], p10).sum()
    return hit.mean(), ev / len(Tix)
def job(f):
    lab = pickle.load(open(f, "rb")); rows = []; dd, pdir = "/home/user/q516/draws_b", "/home/user/t375p/pools"
    cid = str(lab["cid"]); P = lab["P"]; keys = list(P); pos_ = {k: j for j, k in enumerate(keys)}; me = d[d.contest_id == cid]
    if not len(me) or not os.path.exists(f"{dd}/draws_{cid}.npz"): return rows
    z = np.load(f"{dd}/draws_{cid}.npz")
    rooms = d[(d.slate_id == me.slate_id.iloc[0]) & (d.max_per_user == 20) & (d.entry_fee == 3)]
    bds = sorted([b for b in (board(c) for c in rooms.contest_id) if len(b[0]) >= 100], key=lambda b: -len(b[0]))
    if not bds: return rows
    pts, pay = bds[0]; tenth = pts[9]; pay10 = np.r_[pay[:10], np.zeros(len(pay) - 10)]
    act = lambda i: (P[i].get("act_fix") if P[i].get("act_fix") is not None else P[i]["act"]) or 0
    ppm = np.array([float(np.mean(lab["X"][k]["props"])) for k in keys])
    lown = {"h2": np.log(np.maximum(h2(P, keys, ppm), .05) / 100), "ss": np.log(np.maximum(np.nan_to_num(np.array([P[i]["own"] for i in keys], float), nan=.05), .05) / 100)}
    for s in SEEDS:
        g = f"{pdir}/genlab_{cid}_{s}_400_avg.pkl"
        if not os.path.exists(g): continue
        L = [tuple(c) for c in pickle.load(open(g, "rb"))["cands"]]; Lj = np.array([[pos_[i] for i in c] for c in L]); A = np.array([sum(act(i) for i in c) for c in L])
        LO = {k: np.nan_to_num(v[Lj], nan=np.log(.0005)).sum(1) for k, v in lown.items()}
        for dn in ("t1", "t2", "t3"):
            Xd = z[dn].T.astype(np.float32); X = Xd * (ppm / np.maximum(Xd.mean(1), 1e-6))[:, None]; T = sum(X[Lj[:, c]] for c in range(9)).T
            m, sd = T.mean(0), T.std(0); k50 = np.array(selc(L, m + 3 * sd, 50))
            if len(k50) < 20: continue
            arms = {p: k50[ix] for p, ix in PLANS.items()}
            for o in ("h2", "ss"):
                t10 = k50[:10]; low3 = t10[np.argsort(LO[o][t10])[:3]]; rest = [j for j in k50 if j not in set(low3)][:8]
                arms[f"low{o}"] = np.r_[np.tile(low3, 4), rest]
            for arm, ix in arms.items():
                a = A[ix]; ph, ev = top10_ev(T[:, ix], pts, pay); solo = [x > tenth and not np.any(np.abs(pts - x) < .005) for x in a]
                rows.append(dict(yr=str(lab["date"])[:4], date=str(lab["date"]), cid=cid, n=len(pts), seed=s, draw=dn, arm=arm, top3=[L[j] for j in ix[:3]],
                                 lo3=float(np.mean(LO["h2"][ix[:3]])), a=a, h100=pts[99], h01=pts[max(int(.001 * len(pts)) - 1, 0)], h1k=pts[999], pany10=ph, ev10=ev, a10=prize(a, pts, pay10).sum(), any10=float(a.max() > tenth),
                                 solo10=float(any(solo)), g10=a.max() - tenth, prize=prize(a, pts, pay).sum(), mp=pct(a, pts).mean()))
    return rows
if __name__ == "__main__":
    rows = []
    with Pool(int(os.environ.get("NP", 2))) as p:
        for r in p.imap_unordered(job, sorted(glob.glob("/home/user/t375b/labs/lab_*.pkl"))): rows += r
    pd.DataFrame(rows).to_pickle(os.environ.get("OUT", "/home/user/q182/q499.pkl")); print("rows", len(rows))
