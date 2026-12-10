"""Q551: diversity on the k3 distinct 20 (same frame as q550): QB cap (max 2 / 3 lineups per QB), min-uniq u (each pick differs from
every earlier pick by >= u players; 9-man lineups) u = 3/4/5, both on the k3 order (+ .35 exposure cap as selc), vs k3d20 and Q550's
greedy g1.0 / g0.9. Select on one draw set, sim metrics on the other two."""
import os, glob, pickle, numpy as np, pandas as pd
from multiprocessing import Pool
from q279 import selc, board, prize, d
from q424 import pct
from q550 import greedy, SEEDS, SETS
def pick(L, sc, qb, n=20, qcap=None, u=0, cap=.35):
    used, out, qn = {}, [], {}
    for j in np.argsort(-sc):
        if len(out) >= n: break
        c = L[j]
        if any(used.get(i, 0) >= np.ceil(cap * 50) for i in c): continue
        if qcap and qn.get(qb[j], 0) >= qcap: continue
        if u and any(len(set(c) - set(L[k])) < u for k in out): continue
        out.append(j); qn[qb[j]] = qn.get(qb[j], 0) + 1
        for i in c: used[i] = used.get(i, 0) + 1
    return np.array(out)
def job(f):
    lab = pickle.load(open(f, "rb")); rows = []; dd, pdir = "/home/user/q516/draws_b", "/home/user/t375p/pools"
    cid = str(lab["cid"]); P = lab["P"]; keys = list(P); pos_ = {k: j for j, k in enumerate(keys)}; me = d[d.contest_id == cid]
    if not len(me) or not os.path.exists(f"{dd}/draws_{cid}.npz"): return rows
    z = np.load(f"{dd}/draws_{cid}.npz")
    rooms = d[(d.slate_id == me.slate_id.iloc[0]) & (d.max_per_user == 20) & (d.entry_fee == 3)]
    bds = sorted([b for b in (board(c) for c in rooms.contest_id) if len(b[0]) >= 100], key=lambda b: -len(b[0]))
    if not bds: return rows
    pts, pay = bds[0]; tenth, first = pts[9], pts[0]; h1k, h01 = pts[999], pts[max(int(.001 * len(pts)) - 1, 0)]
    act = lambda i: (P[i].get("act_fix") if P[i].get("act_fix") is not None else P[i]["act"]) or 0
    ppm = np.array([float(np.mean(lab["X"][k]["props"])) for k in keys])
    for s in SEEDS:
        g = f"{pdir}/genlab_{cid}_{s}_400_avg.pkl"
        if not os.path.exists(g): continue
        L = [tuple(c) for c in pickle.load(open(g, "rb"))["cands"]]; Lj = np.array([[pos_[i] for i in c] for c in L]); A = np.array([sum(act(i) for i in c) for c in L])
        qb = [next(i for i in c if P[i]["pos"] == "QB") for c in L]
        TT = {}
        for dn in SETS:
            Xd = z[dn].T.astype(np.float32); X = Xd * (ppm / np.maximum(Xd.mean(1), 1e-6))[:, None]; TT[dn] = sum(X[Lj[:, c]] for c in range(9)).T
        for sel in SETS:
            T = TT[sel]; m, sd = T.mean(0), T.std(0); k3 = m + 3 * sd; mx = T.max(1).mean()
            arms = {"k3d20": np.array(selc(L, k3, 50)[:20]), "g1.0": greedy(T >= mx, k3), "g0.9": greedy(T >= .9 * mx, k3)}
            for qc in (2, 3): arms[f"qb{qc}"] = pick(L, k3, qb, qcap=qc)
            for u in (3, 4, 5): arms[f"u{u}"] = pick(L, k3, qb, u=u)
            for arm, ix in arms.items():
                if len(ix) < 20: continue
                a = A[ix]; ev = [TT[e][:, ix].max(1) for e in SETS if e != sel]
                rows.append(dict(yr=str(lab["date"])[:4], date=str(lab["date"]), cid=cid, n=len(pts), seed=s, draw=sel, arm=arm, ix=ix,
                                 p10=np.mean([(v > tenth).mean() for v in ev]), p1=np.mean([(v > first).mean() for v in ev]),
                                 nqb=len({qb[j] for j in ix}), g10=a.max() - tenth, top10=float(a.max() >= tenth), win=float(a.max() >= first),
                                 c1k=int((a >= h1k).sum()), c01=int((a >= h01).sum()), prize=prize(a, pts, pay).sum(), mp=pct(a, pts).mean()))
    return rows
if __name__ == "__main__":
    rows = []
    with Pool(int(os.environ.get("NP", 4))) as p:
        for r in p.imap_unordered(job, sorted(glob.glob("/home/user/t375b/labs/lab_*.pkl"))): rows += r
    pd.DataFrame(rows).to_pickle(os.environ.get("OUT", "/home/user/q182/q551.pkl")); print("rows", len(rows))
