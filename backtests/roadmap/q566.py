"""Q566: g1.0 stability vs draw count. Selection on one 10k set (live), on the pooled 30k (t1+t2+t3), or a consensus of 3 x 10k g1.0 picks
(vote count, ties by pooled k3). Stability = overlap of the 20 chosen on two disjoint draw blocks of equal size (5k, 10k, 15k).
Actual metrics on the real PA boards (no sim scoring: all draws are used for selection). Reference arms k3d20 and q4 on pooled draws."""
import os, glob, pickle, numpy as np, pandas as pd
from multiprocessing import Pool
from q279 import selc, board, prize, d
from q424 import pct
from q550 import greedy
from q563 import capped
SEEDS = [int(x) for x in os.environ.get("SEEDS", "7,11,13,17,19").split(",")]; MEANS = os.environ.get("MEANS", "props")
def g(T): return greedy(T >= T.max(1).mean(), T.mean(0) + 3 * T.std(0))
def cons(Ts, Tp):
    k3 = Tp.mean(0) + 3 * Tp.std(0); v = np.zeros(Tp.shape[1])
    for T in Ts: v[g(T)] += 1
    return np.lexsort((-k3, -v))[:20]
def arms(L, P, Ts):
    Tp = np.concatenate(Ts); k3 = Tp.mean(0) + 3 * Tp.std(0)
    out = {f"g10k_{i}": g(T) for i, T in enumerate(Ts)}
    out.update({"g30k": g(Tp), "cons3": cons(Ts, Tp), "k3d20": np.array(selc(L, k3, 50)[:20]), "q4": capped(L, k3, P, "q", 4)})
    return out
def stab(L, P, Ts):
    Tp = np.concatenate(Ts); n = Tp.shape[0]; rng = np.random.default_rng(0); idx = rng.permutation(n); r = {}
    for m in (5000, 10000, 15000):
        A, B = Tp[idx[:m]], Tp[idx[m:2 * m]]
        r[f"g_{m//1000}k"] = len(set(g(A)) & set(g(B)))
        kA, kB = A.mean(0) + 3 * A.std(0), B.mean(0) + 3 * B.std(0)
        r[f"q4_{m//1000}k"] = len(set(capped(L, kA, P, "q", 4)) & set(capped(L, kB, P, "q", 4)))
        r[f"k3_{m//1000}k"] = len(set(selc(L, kA, 50)[:20]) & set(selc(L, kB, 50)[:20]))
    A3 = [Tp[idx[i * 5000:(i + 1) * 5000]] for i in range(3)]; B3 = [Tp[idx[15000 + i * 5000:15000 + (i + 1) * 5000]] for i in range(3)]
    r["cons_15k"] = len(set(cons(A3, np.concatenate(A3))) & set(cons(B3, np.concatenate(B3))))
    return r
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
    mu = np.array([float(np.mean(lab["X"][k][MEANS])) for k in keys])
    for s in SEEDS:
        gp = f"{pdir}/genlab_{cid}_{s}_400_avg.pkl"
        if not os.path.exists(gp): continue
        L = [tuple(c) for c in pickle.load(open(gp, "rb"))["cands"]]; Lj = np.array([[pos_[i] for i in c] for c in L]); A = np.array([sum(act(i) for i in c) for c in L])
        Ts = []
        for dn in ("t1", "t2", "t3"):
            Xd = z[dn].T.astype(np.float32); X = Xd * (mu / np.maximum(Xd.mean(1), 1e-6))[:, None]; Ts.append(sum(X[Lj[:, c]] for c in range(9)).T)
        st = stab(L, P, Ts)
        for arm, ix in arms(L, P, Ts).items():
            a = A[ix]
            rows.append(dict(yr=str(lab["date"])[:4], cid=cid, seed=s, arm=arm, g10=a.max() - tenth, bp=float((pts < a.max()).mean()),
                             lrank=float(np.log10((np.searchsorted(-pts, -a.max(), side="left") + 1) / len(pts))), prize=prize(a, pts, pay).sum(), mp=pct(a, pts).mean(), **st))
    return rows
if __name__ == "__main__":
    rows = []
    with Pool(int(os.environ.get("NP", 4))) as p:
        for r in p.imap_unordered(job, sorted(glob.glob("/home/user/t375b/labs/lab_*.pkl"))): rows += r
    pd.DataFrame(rows).to_pickle(os.environ["OUT"]); print("rows", len(rows))
