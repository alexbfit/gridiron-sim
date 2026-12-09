"""Q303 (researcher): placebo noise floor for room ROI. Seed 7 pools, ss means. Per rep: multiply each player's draws by (1 + eps), eps ~ N(0, sigma),
rebuild live20 / t3x4+8, grade in $3 20-max rooms. 100 reps at sigma .02 and .05. Reports per-year sd over reps of ROI(t3x4+8) - ROI(live20)
and of ROI(live20') - ROI(live20 base), the mean corr change, and z of the base (unperturbed) diff."""
import os, sys, glob, pickle, numpy as np, pandas as pd
from multiprocessing import Pool
from q279 import selc, board, prize, d
SIG = (.02, .05); R = 100; I = np.arange(20); T38 = np.r_[np.tile(I[:3], 4), I[3:11]]
def job(f):
    lab = pickle.load(open(f, "rb")); cid = str(lab["cid"]); P = lab["P"]; keys = list(P); pos_ = {k: j for j, k in enumerate(keys)}; out = []
    me = d[d.contest_id == cid]; g = f"/home/user/t375p/pools/genlab_{cid}_7_400_avg.pkl"
    if not len(me) or not os.path.exists(g): return out
    rooms = d[(d.slate_id == me.slate_id.iloc[0]) & (d.max_per_user == 20) & (d.entry_fee == 3)]
    boards = [board(c) for c in rooms.contest_id]; boards = [b for b in boards if len(b[0]) >= 100]
    if not boards: return out
    X = np.stack([np.asarray(lab["X"][k]["ss"], np.float32) for k in keys])
    act = lambda i: (P[i].get("act_fix") if P[i].get("act_fix") is not None else P[i]["act"]) or 0
    av = np.array([act(k) for k in keys]); mu = X.mean(1)
    L = [tuple(c) for c in pickle.load(open(g, "rb"))["cands"]]; Lj = np.array([[pos_[i] for i in c] for c in L]); A = np.array([sum(act(i) for i in c) for c in L])
    T0 = X[Lj].sum(1)  # cands x draws
    rng = np.random.default_rng(int(cid) % 2**31)
    def grade(Xm):
        T = Xm[Lj].sum(1); k3 = T.mean(1) + 3 * T.std(1); a = A[selc(L, k3, 50)[0:40:2]]
        return sum(prize(a, p, q).sum() for p, q in boards), sum(prize(a[T38], p, q).sum() for p, q in boards)
    base = grade(X); c0 = np.corrcoef(mu, av)[0, 1]
    out.append(dict(yr=str(lab["date"])[:4], sig=0.0, rep=-1, live=base[0], t38=base[1], cost=60.0 * len(boards), dc=0.0))
    for s in SIG:
        for r in range(R):
            e = 1 + rng.normal(0, s, len(keys)); l, t = grade(X * e[:, None].astype(np.float32))
            out.append(dict(yr=str(lab["date"])[:4], sig=s, rep=r, live=l, t38=t, cost=60.0 * len(boards), dc=np.corrcoef(mu * e, av)[0, 1] - c0))
    return out
if __name__ == "__main__":
    rows = []
    with Pool(4) as p:
        for r in p.imap_unordered(job, sorted(glob.glob("/home/user/t375b/labs/lab_*.pkl"))): rows += r
    df = pd.DataFrame(rows); df.to_pickle("/home/user/q182/q303.pkl")
    for y, g in df.groupby("yr"):
        b = g[g.rep == -1]; bl, bt = b.live.sum() / b.cost.sum() - 1, b.t38.sum() / b.cost.sum() - 1
        print(f"{y} base: live20 {bl:+.1%} t3x4+8 {bt:+.1%} diff {bt-bl:+.1%}")
        for s, h in g[g.rep >= 0].groupby("sig"):
            per = h.groupby("rep")[["live", "t38", "cost"]].sum(); rl = per.live / per.cost - 1; rt = per.t38 / per.cost - 1; dd = rt - rl
            print(f"   sigma {s}: mean |corr change| {h.dc.abs().mean():.4f}; live20' ROI mean {rl.mean():+.1%} sd {rl.std():.1%}; t3x4+8 mean {rt.mean():+.1%} sd {rt.std():.1%}; "
                  f"diff mean {dd.mean():+.1%} sd {dd.std():.1%} P(diff>0) {np.mean(dd>0):.2f}; base diff z vs 0 {(bt-bl)/dd.std():.2f}")
