"""Q592 (main's ask): does g1.0 raise PA win odds or only the best-entry floor? q563 frame (props, 10k t1-t3, 24 PA slates x 5 seeds, select on one set),
arms g1.0 / q4 / k3d20 / t3x4+8 (k3 #1-#3 x4 + #4-#11). Per row: entries in the real top 10 / top 100 / top 0.1%, any $10K+ payout, max single prize,
total prize, gap to 10th, best pct. Rows -> /mnt/project-files/research/q592/q592_lab.pkl. MODE=live: 2026 wk 4-13 (q563e frame) -> q592_2026.pkl."""
import os, sys, glob, pickle, gzip, json, numpy as np, pandas as pd
from multiprocessing import Pool
from q279 import selc, board, prize, d
from q550 import greedy
from q563 import capped
SEEDS = [7, 11, 13, 17, 19]; I = np.arange(20); T38 = np.r_[np.tile(I[:3], 4), I[3:11]]; OUT = "/mnt/project-files/research/q592"
def arms(L, T, P):
    k3 = T.mean(0) + 3 * T.std(0); k50 = np.array(selc(L, k3, 50))
    return {"g1.0": greedy(T >= T.max(1).mean(), k3), "q4": capped(L, k3, P, "q", 4), "k3d20": k50[:20], "t3x4+8": k50[T38]}
def mets(a, pts, pay=None):
    n = len(pts); r = dict(top10c=int((a >= pts[9]).sum()), top100c=int((a >= pts[min(99, n - 1)]).sum()), c01=int((a >= pts[max(int(.001 * n) - 1, 0)]).sum()),
                           g10=float(a.max() - pts[9]), bp=float((pts < a.max()).mean()), n=n)
    if pay is not None:
        pz = prize(a, pts, pay); r.update(any10k=float((pz >= 10000).any()), maxprize=float(pz.max()), prize=float(pz.sum()))
    return r
def job(f):
    lab = pickle.load(open(f, "rb")); rows = []; dd, pdir = "/home/user/q516/draws_b", "/home/user/t375p/pools"
    cid = str(lab["cid"]); P = lab["P"]; keys = list(P); pos_ = {k: j for j, k in enumerate(keys)}; me = d[d.contest_id == cid]
    if not len(me) or not os.path.exists(f"{dd}/draws_{cid}.npz"): return rows
    z = np.load(f"{dd}/draws_{cid}.npz")
    rooms = d[(d.slate_id == me.slate_id.iloc[0]) & (d.max_per_user == 20) & (d.entry_fee == 3)]
    bds = sorted([b for b in (board(c) for c in rooms.contest_id) if len(b[0]) >= 100], key=lambda b: -len(b[0]))
    if not bds: return rows
    pts, pay = bds[0]
    act = lambda i: (P[i].get("act_fix") if P[i].get("act_fix") is not None else P[i]["act"]) or 0
    mu = np.array([float(np.mean(lab["X"][k]["props"])) for k in keys])
    for s in SEEDS:
        g = f"{pdir}/genlab_{cid}_{s}_400_avg.pkl"
        if not os.path.exists(g): continue
        L = [tuple(c) for c in pickle.load(open(g, "rb"))["cands"]]; Lj = np.array([[pos_[i] for i in c] for c in L]); A = np.array([sum(act(i) for i in c) for c in L])
        for dn in ("t1", "t2", "t3"):
            Xd = z[dn].T.astype(np.float32); X = Xd * (mu / np.maximum(Xd.mean(1), 1e-6))[:, None]; T = X[Lj].sum(1).T
            for arm, ix in arms(L, T, P).items():
                rows.append(dict(yr=str(lab["date"])[:4], date=str(lab["date"])[:10], cid=cid, seed=s, draw=dn, arm=arm, **mets(A[ix], pts, pay)))
    return rows
if __name__ == "__main__":
    if os.environ.get("MODE") == "live":
        import q563e_boards as qb
        C = "/home/user/gridiron-sim/backtests/cache/weekly"; rows = []
        for w in range(4, 14):
            pts = qb.board(w); Pl = pickle.load(open(f"{C}/pool_{w}_7.pkl", "rb"))["players"]
            for rs in ("", "_s11", "_s13"):
                zz = json.load(gzip.open(f"/home/user/q555r/sim_{w}{rs}.json.gz")); M = {str(p): np.asarray(s, np.float32) for p, s in zip(zz["players"], zz["scores"])}; nd = len(next(iter(M.values())))
                for s in (7, 11, 13):
                    if not os.path.exists(f"{C}/pool_{w}_{s}.pkl"): continue
                    L = [tuple(c) for c in pickle.load(open(f"{C}/pool_{w}_{s}.pkl", "rb"))["cands"]]
                    T = np.stack([sum(M[i] if i in M else np.full(nd, Pl[i]["proj"], np.float32) for i in c) for c in L], 1); A = np.array([sum(Pl[i]["act"] or 0 for i in c) for c in L])
                    for arm, ix in arms(L, T, Pl).items():
                        rows.append(dict(yr="2026", date=f"wk{w}", cid=f"DK-2026-{w}-main", seed=s, draw=rs or "_s7", arm=arm, room_note="$3K PA stand-in" if w == 6 else "", **mets(A[ix], pts)))
        pd.DataFrame(rows).to_pickle(f"{OUT}/q592_2026.pkl"); print("rows", len(rows))
    else:
        rows = []
        with Pool(4) as p:
            for r in p.imap_unordered(job, sorted(glob.glob("/home/user/t375b/labs/lab_*.pkl"))): rows += r
        pd.DataFrame(rows).to_pickle(f"{OUT}/q592_lab.pkl"); print("rows", len(rows))
