"""Q568: Out-event safety of the live projection swap under g1.0. PA lab (q554 frame, props, 10k sets t1-t3, 5 seeds). Entries = g1.0 20 on t1.
Out events: K random players with exposure in the 20 (QB/RB/WR/TE, weighted by exposure; K 1/2/3; 4 event seeds). Each affected entry gets a replacement:
  proj   live late_swap quick swap: max mean among valid players under the cap (entries are swapped independently)
  cover  coverage-aware: entries in turn take the valid player that adds the most uncovered draws with total >= t (t1, bar t from the build), ties by mean
  cover2 the same on t2 (re-draw control)
Score: real actual (gap to the real 10th, best pct, mean pct, prize), distinct lineups, share of affected entries pulled onto one replacement, and held-out sim
P(any entry >= t) on t3 (t2 for the cover arm's control)."""
import os, glob, pickle, numpy as np, pandas as pd
from multiprocessing import Pool
from q279 import board, prize, d
from q424 import pct
from q550 import greedy
SEEDS = [int(x) for x in os.environ.get("SEEDS", "7,11,13,17,19").split(",")]
def valid(pos):
    c = {p: pos.count(p) for p in ("QB", "RB", "WR", "TE", "DST")}
    return c["QB"] == 1 and c["DST"] == 1 and c["RB"] >= 2 and c["WR"] >= 3 and c["TE"] >= 1 and c["RB"] + c["WR"] + c["TE"] == 7
def job(f):
    lab = pickle.load(open(f, "rb")); rows = []; dd, pdir = "/home/user/q516/draws_b", "/home/user/t375p/pools"
    cid = str(lab["cid"]); P = lab["P"]; keys = list(P); pos_ = {k: j for j, k in enumerate(keys)}; me = d[d.contest_id == cid]
    if not len(me) or not os.path.exists(f"{dd}/draws_{cid}.npz"): return rows
    z = np.load(f"{dd}/draws_{cid}.npz")
    rooms = d[(d.slate_id == me.slate_id.iloc[0]) & (d.max_per_user == 20) & (d.entry_fee == 3)]
    bds = sorted([b for b in (board(c) for c in rooms.contest_id) if len(b[0]) >= 100], key=lambda b: -len(b[0]))
    if not bds: return rows
    pts, pay = bds[0]; tenth = pts[9]
    act = np.array([(P[k].get("act_fix") if P[k].get("act_fix") is not None else P[k]["act"]) or 0 for k in keys], float)
    mu = np.array([float(np.mean(lab["X"][k]["props"])) for k in keys]); pos = [P[k]["pos"] for k in keys]; sal = np.array([P[k]["salary"] for k in keys], float)
    X = {}
    for dn in ("t1", "t2", "t3"):
        Xd = z[dn].T.astype(np.float32); X[dn] = Xd * (mu / np.maximum(Xd.mean(1), 1e-6))[:, None]
    for s in SEEDS:
        g = f"{pdir}/genlab_{cid}_{s}_400_avg.pkl"
        if not os.path.exists(g): continue
        L = [tuple(c) for c in pickle.load(open(g, "rb"))["cands"]]; Lj = np.array([[pos_[i] for i in c] for c in L])
        TT = {dn: X[dn][Lj].sum(1) for dn in X}                      # (cands, draws)
        tb = {dn: TT[dn].max(0).mean() for dn in X}
        ix = greedy((TT["t1"] >= tb["t1"]).T, TT["t1"].mean(1) + 3 * TT["t1"].std(1)); ent = [list(Lj[j]) for j in ix]
        expo = pd.Series([i for e in ent for i in e if pos[i] != "DST"]).value_counts()
        for K in (1, 2, 3):
            for es in range(4):
                rng = np.random.default_rng(es * 7919 + int(cid) % 991 + s * 13 + K)
                outs = set(rng.choice(expo.index.values, size=min(K, len(expo)), replace=False, p=(expo / expo.sum()).values))
                aff = [k for k, e in enumerate(ent) if outs & set(e)]
                arms = {}
                for arm, dn in (("proj", None), ("cover", "t1"), ("cover2", "t2")):
                    new = [list(e) for e in ent]
                    if dn: cov = np.zeros(X[dn].shape[1], bool); [cov.__ior__(X[dn][e].sum(0) >= tb[dn]) for k, e in enumerate(ent) if k not in aff]
                    for k in aff:
                        e = new[k]
                        for o in [i for i in e if i in outs]:
                            rest = [i for i in e if i != o]; rp = [pos[i] for i in rest]; room = 50000 - sal[rest].sum()
                            C = np.array([c for c in range(len(pos)) if c not in e and c not in outs and sal[c] <= room and mu[c] > 0 and valid(rp + [pos[c]])])
                            if not len(C): continue
                            if dn is None: b = C[np.argmax(mu[C])]
                            else:
                                T = X[dn][rest].sum(0)[None, :] + X[dn][C]; gain = ((T >= tb[dn]) & ~cov[None, :]).sum(1) + 1e-6 * mu[C]; b = C[np.argmax(gain)]
                            e = rest + [int(b)]
                        new[k] = e
                        if dn: cov |= X[dn][e].sum(0) >= tb[dn]
                    arms[arm] = new
                for arm, new in arms.items():
                    a = np.array([act[e].sum() for e in new]); ho = "t2" if arm == "proj" else ("t3" if arm == "cover" else "t3")
                    Th = np.stack([X[ho][e].sum(0) for e in new]); reps = pd.Series([tuple(sorted(set(e) - set(o))) for e, o in zip([new[k] for k in aff], [ent[k] for k in aff])])
                    rows.append(dict(yr=str(lab["date"])[:4], cid=cid, seed=s, K=K, es=es, arm=arm, naff=len(aff), g10=a.max() - tenth, bp=float((pts < a.max()).mean()),
                                     mp=pct(a, pts).mean(), prize=prize(a, pts, pay).sum(), ndist=len({tuple(sorted(e)) for e in new}),
                                     top_rep_share=float(reps.value_counts().iloc[0] / len(reps)) if len(reps) else 0.0,
                                     sim_any=float((Th >= tb[ho]).any(0).mean()), sim_any3=float((np.stack([X["t3"][e].sum(0) for e in new]) >= tb["t3"]).any(0).mean())))
    return rows
if __name__ == "__main__":
    rows = []
    with Pool(int(os.environ.get("NP", 4))) as p:
        for r in p.imap_unordered(job, sorted(glob.glob("/home/user/t375b/labs/lab_*.pkl"))): rows += r
    pd.DataFrame(rows).to_pickle(os.environ["OUT"]); print("rows", len(rows))
