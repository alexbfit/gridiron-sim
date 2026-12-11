"""Q431: Sun-Mon top-3 QBs vs main's. Per (date, seed, ranking xk in ss/pp): main lab k3+35% kept 50 (avg pool) top-3 QBs, Sun-Mon k3 top-3 QBs.
Arms on Sun-Mon $3 20-max rooms (t3x4+8): keep (live) vs skip (top-3 slots take the best k3 lineups whose QB is not one of main's top-3 QBs; the tail
#4-#11 is the next 8 of the remaining kept order). Output per date-seed Sun-Mon room multiples for both arms + main's top-3 QB overlap."""
import os, sys, glob, pickle, numpy as np, pandas as pd
from multiprocessing import Pool
from q279 import selc, board, prize, d
SEEDS = [int(x) for x in (sys.argv[1] if len(sys.argv) > 1 else "7,11,13,17").split(",")]
I = np.arange(20); T38 = np.r_[np.tile(I[:3], 4), I[3:11]]
MAIN = {str(pickle.load(open(f, "rb"))["date"])[:10]: f for f in glob.glob("/home/user/t375b/labs/lab_*.pkl")}
def ranked(lab, g, xk):
    P = lab["P"]; keys = list(P); pos_ = {k: j for j, k in enumerate(keys)}; X = np.stack([np.asarray(lab["X"][k][xk], np.float32) for k in keys])
    L = [tuple(c) for c in pickle.load(open(g, "rb"))["cands"]]; Lj = np.array([[pos_[i] for i in c] for c in L]); T = sum(X[Lj[:, c]] for c in range(9)).T
    k50 = selc(L, T.mean(0) + 3 * T.std(0), 50); act = lambda i: (P[i].get("act_fix") if P[i].get("act_fix") is not None else P[i]["act"]) or 0
    qb = [next(P[i]["name"] for i in L[j] if P[i]["pos"] == "QB") for j in k50]; A = np.array([sum(act(i) for i in L[j]) for j in k50]); return qb, A
def job(f):
    lab = pickle.load(open(f, "rb")); rows = []
    if "Sun-Mon" not in lab.get("kind", "") or not lab.get("q400"): return rows
    dt = str(lab["date"])[:10]; mf = MAIN.get(dt)
    if mf is None: return rows
    ml = pickle.load(open(mf, "rb")); cid = str(lab["cid"]); me = d[d.contest_id == cid]
    if not len(me): return rows
    rooms = d[(d.slate_id == me.slate_id.iloc[0]) & (d.max_per_user == 20) & (d.entry_fee == 3)]; bds = [b for b in (board(c) for c in rooms.contest_id) if len(b[0]) >= 100]
    for s in SEEDS:
        g = f"/home/user/labx/gen/lab/genlab_{cid}_{s}_400_avg.pkl"; gm = f"/home/user/t375p/pools/genlab_{ml['cid']}_{s}_400_avg.pkl"
        if not (os.path.exists(g) and os.path.exists(gm)): continue
        for xk, mxk in (("ss", "ss"), ("pp", "props")):
            if xk not in lab["X"][next(iter(lab["P"]))]: continue
            mq, _ = ranked(ml, gm, mxk); q, A = ranked(lab, g, xk); top = set(mq[:3])
            if len(A) < 20: continue
            ok = [j for j in range(len(A)) if q[j] not in top]; first = ok[:3]; rest = [j for j in range(len(A)) if j not in first]
            order = {"keep": list(range(20)), "skip": first + rest}
            for arm, o in order.items():
                a = A[np.array(o[:11])][T38]
                for pts, pay in bds: rows.append(dict(yr=dt[:4], date=dt, seed=s, xk=xk, arm=arm, ov=len(set(q[:3]) & top), m=prize(a, pts, pay).sum() / 60))
    return rows
if __name__ == "__main__":
    rows = []
    with Pool(int(os.environ.get("NP", 1))) as p:
        for r in p.imap_unordered(job, sorted(glob.glob("/home/user/labx/lab_*.pkl"))): rows += r
    df = pd.DataFrame(rows); df.to_pickle("/home/user/q182/q431.pkl")
    k = df[df.arm == "keep"].drop_duplicates(["date", "seed", "xk"])
    print("date-seeds:", len(k) // 2, "| Sun-Mon top-3 QBs that are in main's top-3 (of 3):", k.groupby("xk").ov.mean().round(2).to_dict(), "| share with >= 1:", k.groupby("xk").ov.apply(lambda v: (v > 0).mean()).round(2).to_dict())
    for (xk, y), g in df[df.yr.isin(["2024", "2025"])].groupby(["xk", "yr"]):
        print(f"{xk} {y}: " + " | ".join(f"{a} {q.m.mean()-1:+.0%}" for a, q in g.groupby("arm")) + " | per seed skip-keep: " + ", ".join(f"{s} {100*(h[h.arm=='skip'].m.mean()-h[h.arm=='keep'].m.mean()):+.0f}" for s, h in g.groupby("seed")))
