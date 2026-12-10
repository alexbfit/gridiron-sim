"""Q563: k3 with a cap of N entries per QB (qN) or per QB core (cN: QB + same-team WR/TE in the lineup) vs k3d20 and g1.0.
Lab: q554 frame (props means, 10k sets t1-t3, select on one set, score sim on the others; actual on real PA boards).
Order for capped arms: the k3 kept-50 (selc .35 cap) order, then the rest of the k3 order if the cap leaves < 20."""
import os, glob, pickle, numpy as np, pandas as pd
from multiprocessing import Pool
from q279 import selc, board, prize, d
from q424 import pct
from q550 import greedy
SEEDS = [int(x) for x in os.environ.get("SEEDS", "7,11,13,17,19").split(",")]; MEANS = os.environ.get("MEANS", "props"); SETS = ("t1", "t2", "t3")
def keyf(c, P, kind):
    qb = [i for i in c if P[i]["pos"] == "QB"]
    if not qb: return None
    q = qb[0]
    if kind == "q": return q
    return (q,) + tuple(sorted(i for i in c if P[i]["pos"] in ("WR", "TE") and P[i]["team"] == P[q]["team"]))
def capped(L, k3, P, kind, N, n=20):
    order = list(selc(L, k3, 50)); seen = set(order); order += [j for j in np.argsort(-k3) if j not in seen]
    cnt, out = {}, []
    for j in order:
        k = keyf(L[j], P, kind)
        if cnt.get(k, 0) >= N: continue
        cnt[k] = cnt.get(k, 0) + 1; out.append(j)
        if len(out) == n: break
    return np.array(out)
def arms_for(L, T, P):
    m, sd = T.mean(0), T.std(0); k3 = m + 3 * sd; t = T.max(1).mean()
    A = {"k3d20": np.array(selc(L, k3, 50)[:20]), "g1.0": greedy(T >= t, k3)}
    for kind in ("q", "c"):
        for N in (3, 4): A[f"{kind}{N}"] = capped(L, k3, P, kind, N)
    return A
def job(f):
    lab = pickle.load(open(f, "rb")); rows = []; dd, pdir = "/home/user/q516/draws_b", "/home/user/t375p/pools"
    cid = str(lab["cid"]); P = lab["P"]; keys = list(P); pos_ = {k: j for j, k in enumerate(keys)}; me = d[d.contest_id == cid]
    if not len(me) or not os.path.exists(f"{dd}/draws_{cid}.npz"): return rows
    z = np.load(f"{dd}/draws_{cid}.npz")
    rooms = d[(d.slate_id == me.slate_id.iloc[0]) & (d.max_per_user == 20) & (d.entry_fee == 3)]
    bds = sorted([b for b in (board(c) for c in rooms.contest_id) if len(b[0]) >= 100], key=lambda b: -len(b[0]))
    if not bds: return rows
    pts, pay = bds[0]; tenth, first = pts[9], pts[0]; h1k = pts[999]
    act = lambda i: (P[i].get("act_fix") if P[i].get("act_fix") is not None else P[i]["act"]) or 0
    mu = np.array([float(np.mean(lab["X"][k][MEANS])) for k in keys])
    for s in SEEDS:
        g = f"{pdir}/genlab_{cid}_{s}_400_avg.pkl"
        if not os.path.exists(g): continue
        L = [tuple(c) for c in pickle.load(open(g, "rb"))["cands"]]; Lj = np.array([[pos_[i] for i in c] for c in L]); A = np.array([sum(act(i) for i in c) for c in L])
        TT = {}
        for dn in SETS:
            Xd = z[dn].T.astype(np.float32); X = Xd * (mu / np.maximum(Xd.mean(1), 1e-6))[:, None]; TT[dn] = sum(X[Lj[:, c]] for c in range(9)).T
        for sel in SETS:
            ev = [TT[e] for e in SETS if e != sel]
            for arm, ix in arms_for(L, TT[sel], P).items():
                a = A[ix]; mx = [e[:, ix].max(1) for e in ev]
                nq = len({keyf(L[j], P, "q") for j in ix})
                rows.append(dict(yr=str(lab["date"])[:4], date=str(lab["date"]), cid=cid, n=len(pts), seed=s, draw=sel, arm=arm, nqb=nq,
                                 p10=np.mean([(v > tenth).mean() for v in mx]), g10=a.max() - tenth, top10=float(a.max() >= tenth),
                                 c1k=int((a >= h1k).sum()), prize=prize(a, pts, pay).sum(), mp=pct(a, pts).mean(),
                                 bp=float((pts < a.max()).mean()), lrank=float(np.log10((np.searchsorted(-pts, -a.max(), side="left") + 1) / len(pts)))))
    return rows
if __name__ == "__main__":
    rows = []
    with Pool(int(os.environ.get("NP", 4))) as p:
        for r in p.imap_unordered(job, sorted(glob.glob("/home/user/t375b/labs/lab_*.pkl"))): rows += r
    pd.DataFrame(rows).to_pickle(os.environ["OUT"]); print("rows", len(rows))
