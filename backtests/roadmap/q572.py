"""Q572: does the room choice change under g1.0? Main $3 20-max rooms of every size (q554 frame: props, 10k t1-t3, 24 PA slates x 5 seeds; every
$3 20-max main board >= 100 entries), arms g1.0 / q4 / k3d20 / t3x4+8 (k3). Per room: prize / $60, best single payout. Then the q492 sizing
(B = 25 units of $60, 18 Sundays, 20k seasons, worlds lab / half / none, multipliers shrunk toward .87) with Sun-Mon = live mean-rank t3x4+8 (q565)."""
import os, glob, pickle, numpy as np, pandas as pd
from multiprocessing import Pool
from q279 import selc, board, prize, d
from q550 import greedy
from q563 import capped
SEEDS = [7, 11, 13, 17, 19]; I = np.arange(20); T38 = np.r_[np.tile(I[:3], 4), I[3:11]]
def job(f):
    lab = pickle.load(open(f, "rb")); rows = []; dd, pdir = "/home/user/q516/draws_b", "/home/user/t375p/pools"
    cid = str(lab["cid"]); P = lab["P"]; keys = list(P); pos_ = {k: j for j, k in enumerate(keys)}; me = d[d.contest_id == cid]
    if not len(me) or not os.path.exists(f"{dd}/draws_{cid}.npz"): return rows
    z = np.load(f"{dd}/draws_{cid}.npz")
    rooms = d[(d.slate_id == me.slate_id.iloc[0]) & (d.max_per_user == 20) & (d.entry_fee == 3)]
    bds = [b for b in (board(c) for c in rooms.contest_id) if len(b[0]) >= 100]
    if not bds: return rows
    act = lambda i: (P[i].get("act_fix") if P[i].get("act_fix") is not None else P[i]["act"]) or 0
    mu = np.array([float(np.mean(lab["X"][k]["props"])) for k in keys])
    for s in SEEDS:
        g = f"{pdir}/genlab_{cid}_{s}_400_avg.pkl"
        if not os.path.exists(g): continue
        L = [tuple(c) for c in pickle.load(open(g, "rb"))["cands"]]; Lj = np.array([[pos_[i] for i in c] for c in L]); A = np.array([sum(act(i) for i in c) for c in L])
        for dn in ("t1", "t2", "t3"):
            Xd = z[dn].T.astype(np.float32); X = Xd * (mu / np.maximum(Xd.mean(1), 1e-6))[:, None]; T = sum(X[Lj[:, c]] for c in range(9)).T
            k3 = T.mean(0) + 3 * T.std(0); k50 = np.array(selc(L, k3, 50))
            arms = {"g1.0": greedy(T >= T.max(1).mean(), k3), "q4": capped(L, k3, P, "q", 4), "k3d20": k50[:20], "t3x4+8": k50[T38]}
            for arm, ix in arms.items():
                a = A[ix]
                for pts, pay in bds:
                    pr = prize(a, pts, pay); rows.append(dict(yr=str(lab["date"])[:4], date=str(lab["date"]), seed=s, draw=dn, arm=arm, n=len(pts), m=pr.sum() / 60, top=pr.max()))
    return rows
def sizing(m, SM, arm):
    rng = np.random.default_rng(572); m = m[m.arm == arm]
    both = []
    for k, h in m.groupby(["date", "seed", "draw"]):
        b = h[h.sz == "big"]; s = h[h.sz == "small"]
        if len(b) and len(s): both.append((b.sort_values("n").m.values[-1], s.m.values))
    MU = dict(big=np.mean([v[0] for v in both]), small=np.mean([v[1].mean() for v in both]), sm=SM.mean()); out = {}
    for world in ("lab", "half", "none"):
        w = {"lab": 1, "half": .5, "none": 0}[world]; sc = lambda mu: 1 + (.87 / mu - 1) * (1 - w)
        for plan in ("big", "small", "smonly"):
            R = []
            for _ in range(20000):
                B = 25.0; b = B; lo = b
                for t in range(18):
                    bg, sm_ = both[rng.integers(len(both))]
                    if plan in ("big", "small") and b >= 1: b += (bg * sc(MU["big"]) if plan == "big" else rng.choice(sm_) * sc(MU["small"])) - 1
                    if b >= 1: b += SM[rng.integers(len(SM))] * sc(MU["sm"]) - 1
                    lo = min(lo, b)
                R.append((np.log(max(b, 1e-3) / B) / 18, lo <= B / 2))
            R = np.array(R); out[(world, plan)] = (R[:, 0].mean() * 100, R[:, 1].mean())
    return MU, out
if __name__ == "__main__":
    if not os.path.exists("/home/user/q182/q572.pkl"):
        rows = []
        with Pool(4) as p:
            for r in p.imap_unordered(job, sorted(glob.glob("/home/user/t375b/labs/lab_*.pkl"))): rows += r
        pd.DataFrame(rows).to_pickle("/home/user/q182/q572.pkl")
    m = pd.read_pickle("/home/user/q182/q572.pkl"); m = m[m.yr.isin(["2024", "2025"])]
    m["sz"] = np.where(m.n >= 100000, "big", np.where(m.n < 20000, "small", "mid"))
    pd.set_option("display.width", 220)
    print(m.groupby(["sz", "yr", "arm"]).agg(rooms=("m", "size"), mult=("m", "mean"), p10k=("top", lambda x: (x >= 10000).mean()), p1k=("top", lambda x: (x >= 1000).mean())).round(4).unstack("arm"))
    j = pd.read_pickle("/home/user/q182/q565.pkl"); j = j[j.yr.isin(["2024", "2025"]) & (j.arm == "live_mean_t38")]; SM = (j.prize / 60).values
    for yr in ("2024", "2025", "all"):
        mm = m if yr == "all" else m[m.yr == yr]; SMy = SM if yr == "all" else (j[j.yr == yr].prize / 60).values
        for arm in ("g1.0", "t3x4+8"):
            MU, out = sizing(mm, SMy, arm)
            print(f"{yr} {arm}: room mult big {MU['big']:.2f} small {MU['small']:.2f} SM {MU['sm']:.2f} | " + " | ".join(f"{w} {p}+SM {g:+.2f}%/Sun P(-50%) {r:.3f}" for (w, p), (g, r) in out.items()))
