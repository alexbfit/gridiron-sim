"""Q578: is g1.0 over-exposed to Q/D-tagged players (nflverse pre-game report status), and does it cost real gap? q563 frame (props, 10k t1-t3,
24 PA slates x 5 seeds). Per arm: Q/D slots in the 20, share of entries holding one, Q/D picks' (actual - props mean); arms g1.0 / k3d20 and the same
with Q/D-holding candidates removed (_noQD). Real gap to 10th, best pct, mean pct."""
import os, sys, glob, pickle, numpy as np, pandas as pd
sys.path.insert(0, "/home/user/q182"); import injtags
from multiprocessing import Pool
from q279 import selc, board, prize, d
from q424 import pct
from q550 import greedy
SEEDS = [7, 11, 13, 17, 19]
def job(f):
    lab = pickle.load(open(f, "rb")); rows = []; dd, pdir = "/home/user/q516/draws_b", "/home/user/t375p/pools"
    cid = str(lab["cid"]); P = lab["P"]; keys = list(P); pos_ = {k: j for j, k in enumerate(keys)}; me = d[d.contest_id == cid]
    if not len(me) or not os.path.exists(f"{dd}/draws_{cid}.npz"): return rows
    z = np.load(f"{dd}/draws_{cid}.npz")
    rooms = d[(d.slate_id == me.slate_id.iloc[0]) & (d.max_per_user == 20) & (d.entry_fee == 3)]
    bds = sorted([b for b in (board(c) for c in rooms.contest_id) if len(b[0]) >= 100], key=lambda b: -len(b[0]))
    if not bds: return rows
    pts, pay = bds[0]; tenth = pts[9]; y, w = injtags.wk(lab["date"])
    tg = {k: injtags.tag(y, w, P[k]["team"], P[k]["name"]) for k in keys}; qd = {k for k, t in tg.items() if t in ("Q", "D")}
    act = lambda i: (P[i].get("act_fix") if P[i].get("act_fix") is not None else P[i]["act"]) or 0
    mu = np.array([float(np.mean(lab["X"][k]["props"])) for k in keys]); mud = dict(zip(keys, mu))
    for s in SEEDS:
        g = f"{pdir}/genlab_{cid}_{s}_400_avg.pkl"
        if not os.path.exists(g): continue
        L = [tuple(c) for c in pickle.load(open(g, "rb"))["cands"]]; Lj = np.array([[pos_[i] for i in c] for c in L]); A = np.array([sum(act(i) for i in c) for c in L])
        clean = np.array([not (set(c) & qd) for c in L])
        for dn in ("t1", "t2", "t3"):
            Xd = z[dn].T.astype(np.float32); X = Xd * (mu / np.maximum(Xd.mean(1), 1e-6))[:, None]; T = sum(X[Lj[:, c]] for c in range(9)).T
            k3 = T.mean(0) + 3 * T.std(0); H = T >= T.max(1).mean(); k3c = np.where(clean, k3, -1e9)
            arms = {"g1.0": greedy(H, k3), "k3d20": np.array(selc(L, k3, 50)[:20])}
            if clean.sum() >= 40:
                arms["g1.0_noQD"] = greedy(H & clean[None, :], k3c); arms["k3d20_noQD"] = np.array(selc(L, k3c, 50)[:20])
            for arm, ix in arms.items():
                a = A[ix]; picks = [i for j in ix for i in L[j] if i in qd]
                rows.append(dict(yr=str(lab["date"])[:4], cid=cid, seed=s, draw=dn, arm=arm, nqd_pool=len(qd), qd_slots=len(picks), qd_entries=sum(bool(set(L[j]) & qd) for j in ix),
                                 qd_resid=float(np.mean([act(i) - mud[i] for i in picks])) if picks else np.nan,
                                 pool_qd_share=float(1 - clean.mean()), g10=a.max() - tenth, bp=float((pts < a.max()).mean()), mp=pct(a, pts).mean()))
    return rows
if __name__ == "__main__":
    rows = []
    with Pool(4) as p:
        for r in p.imap_unordered(job, sorted(glob.glob("/home/user/t375b/labs/lab_*.pkl"))): rows += r
    df = pd.DataFrame(rows); df.to_pickle("/home/user/q182/q578.pkl"); pd.set_option("display.width", 220)
    print(df.groupby(["yr", "arm"])[["nqd_pool", "pool_qd_share", "qd_slots", "qd_entries", "qd_resid", "g10", "bp", "mp"]].mean().round(3))
    for base, alt in (("g1.0", "g1.0_noQD"), ("k3d20", "k3d20_noQD"), ("k3d20", "g1.0")):
        b = df[df.arm == base].set_index(["cid", "seed", "draw"]); x = df[df.arm == alt].set_index(["cid", "seed", "draw"]); dd_ = (x[["g10", "bp", "mp", "qd_slots"]] - b.loc[x.index][["g10", "bp", "mp", "qd_slots"]]); dd_["yr"] = x.yr
        for yr in ("2024", "2025"):
            s_ = dd_[dd_.yr == yr].groupby(level=0)[["g10", "bp", "mp", "qd_slots"]].mean()
            print(alt, "-", base, yr, s_.mean().round(3).to_dict(), "t", (s_.mean() / (s_.std() / np.sqrt(len(s_)))).round(1).to_dict())
