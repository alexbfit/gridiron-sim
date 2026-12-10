"""Q560: does g1.0 want a different pool? 10k PA lab (q554 frame: props means, draws_b t1-t3, select on one set, sim P10 on the others).
Pools per (slate, seed s): p400 = avg pool seed s (live-like 400); p800 = union of seed s and the next seed's 400 (deduped);
qbq = p800 with no QB in more than 40 candidates (kept by k3 order); u4 = the avg_u4t2 pool of seed s (min-uniq 4, max-te 2; seeds where it
exists), compared with p400 on the same seeds. Arms: g1.0 on each pool, plus k3d20 on p400 as the reference. t = E[max over that pool]."""
import os, glob, pickle, numpy as np, pandas as pd
from multiprocessing import Pool
from q279 import selc, board, prize, d
from q424 import pct
from q550 import greedy
SEEDS = [7, 11, 13, 17, 19]; NXT = {7: 11, 11: 13, 13: 17, 17: 19, 19: 7}; SETS = ("t1", "t2", "t3")
def job(f):
    lab = pickle.load(open(f, "rb")); rows = []; dd, pdir = "/home/user/q516/draws_b", "/home/user/t375p/pools"
    cid = str(lab["cid"]); P = lab["P"]; keys = list(P); pos_ = {k: j for j, k in enumerate(keys)}; me = d[d.contest_id == cid]
    if not len(me) or not os.path.exists(f"{dd}/draws_{cid}.npz"): return rows
    z = np.load(f"{dd}/draws_{cid}.npz")
    rooms = d[(d.slate_id == me.slate_id.iloc[0]) & (d.max_per_user == 20) & (d.entry_fee == 3)]
    bds = sorted([b for b in (board(c) for c in rooms.contest_id) if len(b[0]) >= 100], key=lambda b: -len(b[0]))
    if not bds: return rows
    pts, pay = bds[0]; tenth = pts[9]
    act = lambda i: (P[i].get("act_fix") if P[i].get("act_fix") is not None else P[i]["act"]) or 0
    mu = np.array([float(np.mean(lab["X"][k]["props"])) for k in keys])
    XX = {}
    for dn in SETS:
        Xd = z[dn].T.astype(np.float32); XX[dn] = Xd * (mu / np.maximum(Xd.mean(1), 1e-6))[:, None]
    ld = lambda g: [tuple(sorted(c)) for c in pickle.load(open(g, "rb"))["cands"]] if os.path.exists(g) else None
    qb = lambda c: next(i for i in c if P[i]["pos"] == "QB")
    for s in SEEDS:
        a400 = ld(f"{pdir}/genlab_{cid}_{s}_400_avg.pkl"); b400 = ld(f"{pdir}/genlab_{cid}_{NXT[s]}_400_avg.pkl")
        if not a400 or not b400: continue
        pools = {"p400": a400, "p800": list(dict.fromkeys(a400 + b400))}
        u4 = ld(f"{pdir}/genlab_{cid}_{s}_400_avg_u4t2.pkl")
        if u4: pools["u4"] = u4
        for sel in SETS:
            ev = [e for e in SETS if e != sel]; cache = {}
            def scores(L):
                k = id(L)
                if k not in cache:
                    Lj = np.array([[pos_[i] for i in c] for c in L]); cache[k] = {dn: sum(XX[dn][Lj[:, c]] for c in range(9)).T for dn in SETS}
                return cache[k]
            arms = {}
            for pn, L in list(pools.items()):
                TT = scores(L); T = TT[sel]; k3 = T.mean(0) + 3 * T.std(0)
                if pn == "p400": arms["k3d20/p400"] = (L, TT, np.array(selc(L, k3, 50)[:20]))
                arms[f"g1.0/{pn}"] = (L, TT, greedy(T >= T.max(1).mean(), k3))
                if pn == "p800":
                    n_q, keep = {}, []
                    for j in np.argsort(-k3):
                        q = qb(L[j])
                        if n_q.get(q, 0) < 40: keep.append(int(j)); n_q[q] = n_q.get(q, 0) + 1
                    keep = np.array(sorted(keep)); Tq = T[:, keep]; kq = k3[keep]
                    ix = keep[greedy(Tq >= Tq.max(1).mean(), kq)]; arms["g1.0/qbq"] = (L, TT, ix)
            for arm, (L, TT, ix) in arms.items():
                a = np.array([sum(act(i) for i in L[j]) for j in ix]); mx = [TT[e][:, ix].max(1) for e in ev]
                rows.append(dict(yr=str(lab["date"])[:4], date=str(lab["date"]), cid=cid, n=len(pts), seed=s, draw=sel, arm=arm, u4seed=("u4" in pools),
                                 p10=np.mean([(v > tenth).mean() for v in mx]), g10=a.max() - tenth, bp=float((pts < a.max()).mean()),
                                 prize=prize(a, pts, pay).sum(), mp=pct(a, pts).mean(), nqb=len({qb(L[j]) for j in ix})))
    return rows
if __name__ == "__main__":
    rows = []
    with Pool(int(os.environ.get("NP", 3))) as p:
        for r in p.imap_unordered(job, sorted(glob.glob("/home/user/t375b/labs/lab_*.pkl"))): rows += r
    pd.DataFrame(rows).to_pickle("/home/user/q182/q560.pkl"); print("rows", len(rows))
