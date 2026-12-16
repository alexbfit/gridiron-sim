"""Q694: NFL big-GPP fee/size map, 2026 wk 4-13 main-slate DK rooms with 10K+ entries (SaberSim archive index; real boards from firebase).
Picks: stored live 400 pools (seed s) ranked k3 on track 3's as-of 10k re-sim of the same seed (s 7/11/13 = 3 draws), kept with the 35% cap / min-uniq 3.
Per room class (fee, max entries) and Sunday: the class's biggest room; k = min(floor(B / fee), max entries), B = $120.
k = 20 -> t3x4+8 (live 20-max plan); k < 20 -> #1..#k; k > 20 -> kept-k. Payouts with ties split, our own copies included."""
import os, sys, json, gzip, pickle, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sel import kept
C = "/home/user/gridiron-sim/backtests/cache/weekly"; B = 120.0
I = np.arange(20); T38 = np.r_[np.tile(I[:3], 4), I[3:11]]
R = pd.read_csv("/home/user/q694_rooms.csv", dtype={"contest_id": str}); R["W"] = ((pd.to_datetime(R.date) - pd.Timestamp("2026-09-13")).dt.days // 7 + 1)
R = R[R.contest_id.map(lambda c: os.path.exists(f"/home/user/q694/b/{c}.npz"))]
R = R.sort_values("entries").groupby(["W", "fee", "mpu"]).tail(1)            # biggest room per class per Sunday
def payout(e, pts, pay):
    ours = np.sort(e)[::-1]; lad = np.concatenate([pay, np.zeros(len(e) + 5)]); got = []
    for s in e:
        rk = (pts > s + 1e-6).sum() + (ours > s + 1e-6).sum(); t = (np.abs(pts - s) <= 1e-6).sum() + (np.abs(ours - s) <= 1e-6).sum(); got.append(lad[rk:rk + t].mean())
    return np.array(got)
if __name__ == "__main__":
    rows = []
    for W in range(4, 14):
        for s in (7, 11, 13):
            pf = f"{C}/pool_{W}_{s}.pkl"
            if not os.path.exists(pf): continue
            p = pickle.load(open(pf, "rb")); P = {str(k): v for k, v in pickle.load(open(f"{C}/pool_{W}_7.pkl", "rb"))["players"].items()}; L = [tuple(map(str, c)) for c in p["cands"]]
            A = np.array([sum((P[i].get("act") or 0) for i in c) for c in L], float)
            z = json.load(gzip.open(f"/home/user/q555r/sim_{W}{'' if s == 7 else f'_s{s}'}.json.gz")); M = {str(q): np.asarray(x, np.float32) for q, x in zip(z["players"], z["scores"])}; nd = len(next(iter(M.values())))
            T = np.stack([sum(M[i] if i in M else np.full(nd, float(P[i].get("proj") or 0), np.float32) for i in c) for c in L], 1); o = np.argsort(-(T.mean(0) + 3 * T.std(0)))
            K50 = kept(o, L); cache = {}
            for r in R[R.W == W].itertuples():
                k = int(min(B // r.fee, r.mpu))
                if k < 1: continue
                if k == 20: ix = [K50[i] for i in T38]
                elif k < 20: ix = K50[:k]
                else: ix = cache.setdefault(k, kept(o, L, cap_n=k))
                e = A[ix]; z2 = np.load(f"/home/user/q694/b/{r.contest_id}.npz"); pts, pay = z2["pts"].astype(float), z2["pay"].astype(float); N = len(pts)
                g = payout(e, pts, pay)
                rows.append(dict(W=W, seed=s, cid=r.contest_id, fee=r.fee, mpu=r.mpu, N=N, k=len(e), cost=len(e) * r.fee, usd=g.sum(), best=g.max(), first=pay[0],
                                 h1k=int(g.max() >= 1000), h10k=int(g.max() >= 10000), h100k=int(g.max() >= 100000), top1=int((e >= pts[max(0, int(.01 * N) - 1)]).sum()),
                                 t01=int((e >= pts[max(0, int(.001 * N) - 1)]).sum()), fair=len(e) * pay.sum() / N))
        print(W, len(rows), flush=True)
    D = pd.DataFrame(rows); os.makedirs("/mnt/project-files/research/q694", exist_ok=True); D.to_pickle("/mnt/project-files/research/q694/q694.pkl")
    rng = np.random.default_rng(0)
    def summ(d):
        g = d.groupby("W").agg(h1k=("h1k", "mean"), h10k=("h10k", "mean"), h100k=("h100k", "mean"), usd=("usd", "mean"), cost=("cost", "mean"), fair=("fair", "mean"), t01=("t01", "mean"), N=("N", "mean"), first=("first", "mean"))
        bw = g.usd.idxmax(); h = g.drop(bw); bs = [g.iloc[rng.integers(0, len(g), len(g))] for _ in range(2000)]
        q = lambda f: np.percentile([f(b) for b in bs], [5, 95])
        roi = lambda x: x.usd.sum() / x.cost.sum()
        return pd.Series(dict(weeks=len(g), N=g.N.median(), first=g["first"].median(), k=d.k.median(), cost=g.cost.mean(), p1k=g.h1k.mean(), p1k_ci=tuple(q(lambda b: b.h1k.mean()).round(2)), p10k=g.h10k.mean(),
                              p10k_ci=tuple(q(lambda b: b.h10k.mean()).round(2)), p100k=g.h100k.mean(), t01=g.t01.mean(), rtn=roi(g), rtn_ci=tuple(q(roi).round(2)), rtn_xbest=roi(h), vs_fair_xbest=h.usd.sum() / h.fair.sum(), best_wk=int(bw)))
    pd.set_option("display.width", 300); pd.set_option("display.max_columns", 30)
    T = D.groupby(["fee", "mpu"]).apply(summ); print(T.round(3).to_string()); T.to_csv("/mnt/project-files/research/q694/q694_table.csv")
