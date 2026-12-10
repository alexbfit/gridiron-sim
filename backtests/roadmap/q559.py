"""Q559: 4 PM re-cover under g1.0. PA lab (q554 frame, props, 10k t1-t3, 5 seeds). Entries = g1.0 20 on t1. At the 4 PM lock the 1 PM players' points are
the real actuals; late-game slots (gametime >= 16:00, games.csv) are swappable. Conditional bar t' = mean over draws of the pool's best (early actual + late draws).
Arms: none; recover (t1): entries in turn take the late configuration (q427-style candidate set: top late players by p99 + current) that adds the most
uncovered draws with total >= t', ties by mean; recover2 = same on t2 (re-draw control). Score real actual (gap to 10th, best pct, mean pct, prize) and
held-out sim on t3: P(any entry >= real 10th), P(any >= t'_t3)."""
import os, glob, pickle, itertools, numpy as np, pandas as pd
from multiprocessing import Pool
from q279 import board, prize, d
from q424 import pct
from q550 import greedy
SEEDS = [int(x) for x in os.environ.get("SEEDS", "7,11,13,17,19").split(",")]
G = pd.read_csv("/home/user/ext_dl/games.csv", usecols=["gameday", "gametime", "home_team", "away_team"]); NT = lambda t: {"LA": "LAR", "JAC": "JAX", "WSH": "WAS"}.get(t, t)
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
    gd = G[G.gameday == str(lab["date"])[:10]]; lg = {frozenset((NT(r.home_team), NT(r.away_team))) for r in gd.itertuples() if str(r.gametime) >= "16:00"}
    late = np.array([frozenset(NT(t) for t in P[k]["game"].split("_")) in lg for k in keys])
    if late.sum() == 0: return rows
    act = np.array([(P[k].get("act_fix") if P[k].get("act_fix") is not None else P[k]["act"]) or 0 for k in keys], float)
    mu = np.array([float(np.mean(lab["X"][k]["props"])) for k in keys]); pos = [P[k]["pos"] for k in keys]; sal = np.array([P[k]["salary"] for k in keys], float)
    X = {}
    for dn in ("t1", "t2", "t3"):
        Xd = z[dn].T.astype(np.float32); Xd = Xd * (mu / np.maximum(Xd.mean(1), 1e-6))[:, None]; Xd[~late] = act[~late, None]; X[dn] = Xd   # early = actual
    lid = np.where(late)[0]
    for s in SEEDS:
        g = f"{pdir}/genlab_{cid}_{s}_400_avg.pkl"
        if not os.path.exists(g): continue
        L = [tuple(c) for c in pickle.load(open(g, "rb"))["cands"]]; Lj = np.array([[pos_[i] for i in c] for c in L])
        Xu = z["t1"].T.astype(np.float32); Xu = Xu * (mu / np.maximum(Xu.mean(1), 1e-6))[:, None]; Tu = Xu[Lj].sum(1)   # pre-lock build on t1
        ix = greedy((Tu >= Tu.max(0).mean()).T, Tu.mean(1) + 3 * Tu.std(1)); ent = [list(Lj[j]) for j in ix]
        tb = {dn: X[dn][Lj].sum(1).max(0).mean() for dn in X}
        arms = {"none": ent}
        for arm, dn in (("recover", "t1"), ("recover2", "t2")):
            Xd = X[dn]; p99 = np.quantile(Xd[lid], .99, axis=1); top = list(lid[np.argsort(-p99)])
            cov = np.zeros(Xd.shape[1], bool); new = []
            for e in ent:
                E = [i for i in e if not late[i]]; S = [i for i in e if late[i]]; k = len(S)
                if k == 0: new.append(e); cov |= Xd[e].sum(0) >= tb[dn]; continue
                size = {1: 40, 2: 40, 3: 30, 4: 22, 5: 16}.get(k, 13); C = list(dict.fromkeys(top[:size] + S)); C = [c for c in C if c not in E]
                epos = [pos[i] for i in E]; esal = sal[E].sum(); base = Xd[E].sum(0)
                cb = [c for c in itertools.combinations(C, k) if esal + sal[list(c)].sum() <= 50000 and valid(epos + [pos[i] for i in c])]
                cb = np.array(cb); best, bg = list(S), -1.0
                for j0 in range(0, len(cb), 512):
                    blk = cb[j0:j0 + 512]; T = base[None, :] + Xd[blk].sum(1); gain = ((T >= tb[dn]) & ~cov[None, :]).sum(1) + 1e-6 * mu[blk].sum(1)
                    j = int(np.argmax(gain))
                    if gain[j] > bg: bg, best = float(gain[j]), list(blk[j])
                ne = E + [int(i) for i in best]; new.append(ne); cov |= Xd[ne].sum(0) >= tb[dn]
            arms[arm] = new
        for arm, new in arms.items():
            a = np.array([act[e].sum() for e in new]); Th = np.stack([X["t3"][e].sum(0) for e in new])
            rows.append(dict(yr=str(lab["date"])[:4], cid=cid, seed=s, arm=arm, nlate=int(late.sum()), nsw=int(sum(set(x) != set(y) for x, y in zip(new, ent))),
                             g10=a.max() - tenth, bp=float((pts < a.max()).mean()), mp=pct(a, pts).mean(), prize=prize(a, pts, pay).sum(),
                             sim10=float((Th >= tenth).any(0).mean()), simt=float((Th >= tb["t3"]).any(0).mean()), top10=float(a.max() >= tenth)))
    return rows
if __name__ == "__main__":
    rows = []
    with Pool(int(os.environ.get("NP", 4))) as p:
        for r in p.imap_unordered(job, sorted(glob.glob("/home/user/t375b/labs/lab_*.pkl"))): rows += r
    pd.DataFrame(rows).to_pickle(os.environ["OUT"]); print("rows", len(rows))
