"""Q285/Q286/Q287 (researcher): draw curve for the concentrated top 3. Per lab Sunday, regenerate draws with T3-75's copula (t375_build cor())
and each player's quantile ladder read back from the lab's own 2k ss draws, new seeds. Top 3 by k3 (35% cap kept 50, kept[0:40:2]) on:
orig2k (the lab draws the generator also saw), new2k, new5k, new10k, a second independent new10k (agreement), and bag5 (mean k3 rank over 5 independent new 2k sets).
t3x4+8 ROI in $3 20-max rooms; pools: single seeds 7/11/13 and union 7-11-13. Q286 = orig2k vs new2k; Q287 = bag5 vs new10k."""
import os, glob, pickle, numpy as np, pandas as pd
from multiprocessing import Pool
from scipy import stats
from q279 import selc, board, prize, d
from _t375cor import cor
U = np.array([.001, .25, .5, .75, .85, .95, .99, .9995])
def job(f):
    lab = pickle.load(open(f, "rb")); cid = str(lab["cid"]); P = lab["P"]; keys = list(P); pos_ = {k: j for j, k in enumerate(keys)}; rows, ag = [], []
    me = d[d.contest_id == cid]
    if not len(me): return rows, ag
    rooms = d[(d.slate_id == me.slate_id.iloc[0]) & (d.max_per_user == 20) & (d.entry_fee == 3)]
    X0 = np.stack([np.asarray(lab["X"][k]["ss"], np.float32) for k in keys]).T
    pl = []
    for k in keys:
        p = dict(P[k]); p["rk"] = sum(1 for j in keys if P[j]["team"] == p["team"] and P[j]["pos"] == p["pos"] and P[j]["proj"] > p["proj"]); pl.append(p)
    n = len(pl); R = np.eye(n)
    for a in range(n):
        for b in range(a + 1, n):
            if pl[a]["game"] == pl[b]["game"]: R[a, b] = R[b, a] = cor(pl[a], pl[b])
    w, V = np.linalg.eigh(R); R = V @ np.diag(np.clip(w, 1e-3, None)) @ V.T; dd = np.sqrt(np.diag(R)); R = R / dd[:, None] / dd[None, :]; Ch = np.linalg.cholesky(R).T
    Y = np.quantile(X0, U, axis=0); Y = np.maximum.accumulate(Y, axis=0); mu0 = X0.mean(0)
    rng = np.random.default_rng(int(cid) % 2**31 + 99)
    def draws(m):
        Z = stats.norm.cdf(rng.standard_normal((m, n)) @ Ch); out = np.empty((m, n), np.float32)
        for j in range(n): out[:, j] = np.interp(Z[:, j], U, Y[:, j])
        return out * (mu0 / np.maximum(out.mean(0), .1))[None, :]
    D = {"orig2k": X0, "new2k": draws(2000), "new5k": draws(5000), "new10k": draws(10000), "new10kB": draws(10000)}
    bags = [draws(2000) for _ in range(5)]
    act = lambda i: (P[i].get("act_fix") if P[i].get("act_fix") is not None else P[i]["act"]) or 0
    boards = {r.contest_id: board(r.contest_id) for _, r in rooms.iterrows()}
    for ss_ in [(7,), (11,), (13,), (7, 11, 13)]:
        s = "-".join(map(str, ss_)); gs = [f"/home/user/t375p/pools/genlab_{cid}_{x}_400_avg.pkl" for x in ss_]
        if not all(os.path.exists(g) for g in gs): continue
        L = list(dict.fromkeys(tuple(sorted(c)) for g in gs for c in pickle.load(open(g, "rb"))["cands"])); Lj = np.array([[pos_[i] for i in c] for c in L])
        A = np.array([sum(act(i) for i in c) for c in L]); tops = {}
        def k3of(XX): T = XX[:, Lj].sum(2); return T.mean(0) + 3 * T.std(0)
        scores = {nm: k3of(XX) for nm, XX in D.items()}
        rk = np.mean([(-k3of(b)).argsort().argsort() for b in bags], 0); scores["bag5"] = -rk
        idx = np.arange(20); ix = np.r_[np.tile(idx[:3], 4), idx[3:11]]
        for nm, sc in scores.items():
            kept = selc(L, sc, 50)[0:40:2]; tops[nm] = set(kept[:3]); a = A[kept][ix]
            for c, (pts, pay) in boards.items():
                if len(pts) < 100: continue
                p = prize(a, pts, pay); t1v = pay[max(0, int(.01 * len(pts)) - 1)]
                rows.append(dict(date=str(lab["date"]), cid=c, seed=s, arm=nm, prize=p.sum(), cost=3 * len(a), t1=int((p >= t1v).sum()) if t1v > 0 else 0, win=int(p.max() >= pay[0] - 1e-6)))
        ag.append(dict(date=str(lab["date"]), seed=s, o_n2=len(tops["orig2k"] & tops["new2k"]), n10_10B=len(tops["new10k"] & tops["new10kB"]), n2_10=len(tops["new2k"] & tops["new10k"]),
                       n5_10=len(tops["new5k"] & tops["new10k"]), bag_10=len(tops["bag5"] & tops["new10k"])))
    return rows, ag
if __name__ == "__main__":
    rows, ag = [], []
    with Pool(4) as p:
        for r, a in p.imap_unordered(job, sorted(glob.glob("/home/user/t375b/labs/lab_*.pkl"))): rows += r; ag += a; print(len(ag), flush=True)
    df = pd.DataFrame(rows); df["yr"] = df.date.str[:4]; ag = pd.DataFrame(ag); df.to_pickle("/home/user/q182/q285.pkl"); ag.to_pickle("/home/user/q182/q285ag.pkl")
    ag["u"] = ag.seed.str.contains("-"); print("top-3 overlap (of 3), u=union:"); print(ag.groupby("u")[["o_n2", "n2_10", "n5_10", "n10_10B", "bag_10"]].mean().round(2))
    df["u"] = np.where(df.seed.str.contains("-"), "union3", "single")
    for (u, arm), g in df.groupby(["u", "arm"]):
        print(f"{u:6} {arm:7} t3x4+8 " + " | ".join(f"{y}: ROI {h.prize.sum()/h.cost.sum()-1:+.1%} t1 {h.t1.mean():.2f} wins {h.win.sum()}" for y, h in g.groupby("yr")))
