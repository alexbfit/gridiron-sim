"""Q694b: which 12 / 24 lineups for the $5 150-max main room (also the $20 Milly x6 as a check). Same frame as q694 (stored live pools,
seeds 7/11/13 with their as-of re-sims, all $5 150-max 10K+ rooms per Sunday). Arms per k: kept-k (distinct, 35% cap), copies (#1-3 x c + next),
core1 (one lineup per QB + same-team WR/TE core, k3 order), q2 (max 2 per QB). Ties split incl. our copies; field copies sit in the real board."""
import os, sys, json, gzip, pickle, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sel import kept, capby
from q694 import payout, C
R = pd.read_csv("/home/user/q694_rooms.csv", dtype={"contest_id": str}); R["W"] = ((pd.to_datetime(R.date) - pd.Timestamp("2026-09-13")).dt.days // 7 + 1)
R = R[R.contest_id.map(lambda c: os.path.exists(f"/home/user/q694/b/{c}.npz")) & (R.mpu == 150) & R.fee.isin([5.0, 20.0])]
rows = []
for W in range(4, 14):
    for s in (7, 11, 13):
        pf = f"{C}/pool_{W}_{s}.pkl"
        if not os.path.exists(pf): continue
        p = pickle.load(open(pf, "rb")); P = {str(k): v for k, v in pickle.load(open(f"{C}/pool_{W}_7.pkl", "rb"))["players"].items()}; L = [tuple(map(str, c)) for c in p["cands"]]
        A = np.array([sum((P[i].get("act") or 0) for i in c) for c in L], float)
        z = json.load(gzip.open(f"/home/user/q555r/sim_{W}{'' if s == 7 else f'_s{s}'}.json.gz")); M = {str(q): np.asarray(x, np.float32) for q, x in zip(z["players"], z["scores"])}; nd = len(next(iter(M.values())))
        T = np.stack([sum(M[i] if i in M else np.full(nd, float(P[i].get("proj") or 0), np.float32) for i in c) for c in L], 1); o = np.argsort(-(T.mean(0) + 3 * T.std(0)))
        K400 = kept(o, L, cap_n=400, cap=1.0); qb = [next((i for i in c if P[i]["pos"] == "QB"), c[0]) for c in L]
        core = [(q, frozenset(i for i in c if P[i]["pos"] in ("WR", "TE") and P[i]["team"] == P[q]["team"])) for c, q in zip(L, qb)]
        arms = {}
        for k in (6, 12, 24):
            Kk = kept(o, L, cap_n=k); arms[f"kept{k}"] = Kk
            K50 = kept(o, L)
            if k == 6: arms["c6:3x2"] = [K50[i] for i in (0, 1, 2) * 2]
            if k == 12: arms["c12:3x2+6"] = [K50[i] for i in (0, 1, 2) * 2] + K50[3:9]; arms["c12:3x4"] = [K50[i] for i in (0, 1, 2) * 4]
            if k == 24: arms["c24:3x4+12"] = [K50[i] for i in (0, 1, 2) * 4] + K50[3:15]; arms["c24:t3x4+8x1.2"] = [K50[i] for i in (0, 1, 2) * 4] + K50[3:11] + K50[0:4]
            arms[f"core{k}"] = capby(K400, core, 1, n=k); arms[f"q2_{k}"] = capby(K400, qb, 2, n=k)
        for r in R[R.W == W].itertuples():
            z2 = np.load(f"/home/user/q694/b/{r.contest_id}.npz"); pts, pay = z2["pts"].astype(float), z2["pay"].astype(float); N = len(pts)
            for arm, ix in arms.items():
                k = len(ix)
                if r.fee == 20 and k != 6: continue
                if r.fee == 5 and k == 6: continue
                e = A[ix]; g = payout(e, pts, pay); d = len(set(ix))
                rows.append(dict(W=W, seed=s, cid=r.contest_id, fee=r.fee, N=N, arm=arm, k=k, dist=d, cost=k * r.fee, usd=g.sum(), best=g.max(), h1k=int(g.max() >= 1e3), h10k=int(g.max() >= 1e4),
                                 t01=int((e >= pts[max(0, int(.001 * N) - 1)]).sum()), t01d=int((A[sorted(set(ix))] >= pts[max(0, int(.001 * N) - 1)]).sum()), top1=int((e >= pts[max(0, int(.01 * N) - 1)]).sum()),
                                 sh10k=float((pay >= 1e4).sum() / N), fair=k * pay.sum() / N))
    print(W, len(rows), flush=True)
D = pd.DataFrame(rows); D.to_pickle("/mnt/project-files/research/q694/q694b.pkl")
rng = np.random.default_rng(0)
def summ(d):
    g = d.groupby("W").agg(usd=("usd", "sum"), cost=("cost", "sum"), fair=("fair", "sum"), h1k=("h1k", "mean"), h10k=("h10k", "mean"))
    bw = g.usd.idxmax(); h = g.drop(bw); roi = lambda x: x.usd.sum() / x.cost.sum(); bs = [roi(g.iloc[rng.integers(0, len(g), len(g))]) for _ in range(2000)]
    rate = d.t01d.sum() / d.dist.sum() / .001                                  # per-distinct-lineup top-0.1% multiplier vs field
    p10 = (1 - (1 - np.minimum(1, rate * d.sh10k)) ** d.dist).mean()
    return pd.Series(dict(k=d.k.median(), dist=d.dist.median(), rooms=d.cid.nunique(), rtn=roi(g), rtn_ci=tuple(np.percentile(bs, [5, 95]).round(2)), rtn_xbest=roi(h), vs_fair_xbest=h.usd.sum() / h.fair.sum(),
                          top01_mult=rate, top1_per_entry=d.top1.sum() / d.k.sum(), real_1k=g.h1k.mean(), real_10k=g.h10k.mean(), model_P10k=p10, best_wk=int(bw)))
pd.set_option("display.width", 250)
T = D.groupby(["fee", "arm"]).apply(summ); print(T.round(4).to_string()); T.to_csv("/mnt/project-files/research/q694/q694b_table.csv")
