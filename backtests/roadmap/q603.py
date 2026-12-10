"""Q603 (researcher): when an Out player sits in a copied t3x4+8 lineup (#1-#3 x4), should the 4 copies get different replacements?
PA lab, q568 Out simulation on the q592/q601 frame (props, 10k sets, 5 seeds). Entries = t3x4+8 from the k3 order on t1 (selc 50).
Out events: K (1, 2) players drawn from the non-DST players of the copied #1-#3 lineups, weighted by exposure in the 20; 6 event seeds.
Every affected entry is re-filled slot by slot from valid players under the salary cap ranked by props mean:
  same   today's swap: every copy gets the top replacement
  d4     the 4 copies of a lineup get the 1st/2nd/3rd/4th replacement
  d2     the 4 copies get the 1st, 1st, 2nd, 2nd
Non-copied entries (#4-#11) always get the top replacement. Re-draw control: the same three arms on entries picked on t2 (ctl_*).
Per row: per-entry prizes (pz), summed $500+, top-0.1% count, P($1K+), top10, prize, gap10. Out: /mnt/project-files/research/q603/q603_lab.pkl."""
import os, glob, pickle, numpy as np, pandas as pd
from multiprocessing import Pool
from q279 import selc, board, prize, d
from q568 import valid
SEEDS = [7, 11, 13, 17, 19]; I = np.arange(20); T38 = np.r_[np.tile(I[:3], 4), I[3:11]]
def refill(e, outs, mu, pos, sal, rank):
    for o in [i for i in e if i in outs]:
        rest = [i for i in e if i != o]; rp = [pos[i] for i in rest]; room = 50000 - sal[rest].sum()
        C = np.array([c for c in range(len(pos)) if c not in e and c not in outs and sal[c] <= room and mu[c] > 0 and valid(rp + [pos[c]])])
        if not len(C): continue
        C = C[np.argsort(-mu[C])]; e = rest + [int(C[min(rank, len(C) - 1)])]
    return e
def job(f):
    pf = f"/home/user/q182/q603parts/{os.path.basename(f)}"
    if os.path.exists(pf): return pickle.load(open(pf, "rb"))
    rows = job_(f); os.makedirs(os.path.dirname(pf), exist_ok=True); pickle.dump(rows, open(pf + ".part", "wb")); os.replace(pf + ".part", pf); return rows
def job_(f):
    lab = pickle.load(open(f, "rb")); rows = []; dd, pdir = "/home/user/q516/draws_b", "/home/user/t375p/pools"
    cid = str(lab["cid"]); P = lab["P"]; keys = list(P); pos_ = {k: j for j, k in enumerate(keys)}; me = d[d.contest_id == cid]
    if not len(me) or not os.path.exists(f"{dd}/draws_{cid}.npz"): return rows
    z = np.load(f"{dd}/draws_{cid}.npz")
    rooms = d[(d.slate_id == me.slate_id.iloc[0]) & (d.max_per_user == 20) & (d.entry_fee == 3)]
    bds = sorted([b for b in (board(c) for c in rooms.contest_id) if len(b[0]) >= 100], key=lambda b: -len(b[0]))
    if not bds: return rows
    pts, pay = bds[0]; n = len(pts); c01 = pts[max(int(.001 * n) - 1, 0)]
    act = np.array([(P[k].get("act_fix") if P[k].get("act_fix") is not None else P[k]["act"]) or 0 for k in keys], float)
    mu = np.array([float(np.mean(lab["X"][k]["props"])) for k in keys]); pos = [P[k]["pos"] for k in keys]; sal = np.array([P[k]["salary"] for k in keys], float)
    for s in SEEDS:
        g = f"{pdir}/genlab_{cid}_{s}_400_avg.pkl"
        if not os.path.exists(g): continue
        L = [tuple(c) for c in pickle.load(open(g, "rb"))["cands"]]; Lj = np.array([[pos_[i] for i in c] for c in L])
        for set_, dn in (("", "t1"), ("ctl_", "t2")):
            Xd = z[dn].T.astype(np.float32); X = Xd * (mu / np.maximum(Xd.mean(1), 1e-6))[:, None]; T = X[Lj].sum(1).T
            k50 = np.array(selc(L, T.mean(0) + 3 * T.std(0), 50)); ent = [list(Lj[j]) for j in k50[T38]]
            core = [i for j in k50[:3] for i in Lj[j] if pos[i] != "DST"]; expo = pd.Series([i for e in ent for i in e if i in set(core)]).value_counts()
            for K in (1, 2):
                for es in range(6):
                    rng = np.random.default_rng(es * 7919 + int(cid) % 991 + s * 13 + K)
                    outs = set(rng.choice(expo.index.values, size=min(K, len(expo)), replace=False, p=(expo / expo.sum()).values))
                    for arm, rk in (("same", (0, 0, 0, 0)), ("d4", (0, 1, 2, 3)), ("d2", (0, 0, 1, 1))):
                        new = []
                        for k, e in enumerate(ent):
                            if not outs & set(e): new.append(e); continue
                            r = rk[k // 3] if k < 12 else 0          # entries 0-11 are #1-#3 x4 in tile order: copy index = k // 3
                            new.append(refill(list(e), outs, mu, pos, sal, r))
                        a = np.array([act[e].sum() for e in new]); pz = prize(a, pts, pay)
                        rows.append(dict(yr=str(lab["date"])[:4], date=str(lab["date"])[:10], cid=cid, seed=s, K=K, es=es, arm=set_ + arm, naff=sum(bool(outs & set(e)) for e in ent),
                                         s500=float(pz[pz >= 500].sum()), c01=int((a >= c01).sum()), p1k=float((pz >= 1000).any()), top10=int((a >= pts[9]).sum()),
                                         prize=float(pz.sum()), g10=float(a.max() - pts[9]), ndist=len({tuple(sorted(e)) for e in new}), pz=np.round(pz, 2)))
    return rows
if __name__ == "__main__":
    rows = []
    with Pool(int(os.environ.get("NW", 2))) as p:
        for r in p.imap_unordered(job, sorted(glob.glob("/home/user/t375b/labs/lab_*.pkl"))): rows += r
    os.makedirs("/mnt/project-files/research/q603", exist_ok=True); pd.DataFrame(rows).to_pickle("/mnt/project-files/research/q603/q603_lab.pkl"); print("rows", len(rows))
