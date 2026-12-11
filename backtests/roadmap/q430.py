"""Q430: Sun-Mon plans distinct (top20) vs t3x4+8 vs Q419 deep (#1 x4, #2-3 x2, #4-7 x2, #8-11 x1), ss/pp/mx ranking on avg pools. Old: Q421: q400 with every arm on the avg (SS-generated) pools and only the k3 ranking draws changed (q412-style), Sun-Mon only, per seed. Old doc: Q400: Early Only $3 20-max rooms under different projection means. Arms: ss (existing seed pools 'avg' = SS draws), pp (props from the same-date main lab), mx (50/50), bl (2026 live blend). Pool and k3 ranking both use the arm's draws; actual points are the same. argv seeds."""
import os, sys, glob, pickle, numpy as np, pandas as pd
from multiprocessing import Pool
from q279 import selc, board, prize, d
SEEDS = [int(x) for x in sys.argv[1].split(",")]; ARMS = {"ss": ("avg", "ss"), "pp": ("avg", "pp"), "mx": ("avg", "mx")}
I = np.arange(20); PL = {"top20": I, "t3x4+8": np.r_[np.tile(I[:3], 4), I[3:11]], "deep": np.r_[[0] * 4, np.tile(I[1:3], 2), np.tile(I[3:7], 2), I[7:11]]}
def job(f):
    lab = pickle.load(open(f, "rb")); rows = []
    kind = "sunmon" if "Sun-Mon" in lab.get("kind", "") else None
    if kind is None: return rows
    cid = str(lab["cid"]); P = lab["P"]; keys = list(P); pos_ = {k: j for j, k in enumerate(keys)}; me = d[d.contest_id == cid]
    if not len(me): return rows
    rooms = d[(d.slate_id == me.slate_id.iloc[0]) & (d.max_per_user == 20) & (d.entry_fee == 3)]; bds = [b for b in (board(c) for c in rooms.contest_id) if len(b[0]) >= 100]
    act = lambda i: (P[i].get("act_fix") if P[i].get("act_fix") is not None else P[i]["act"]) or 0
    for arm, (pm, xk) in ARMS.items():
        if xk not in lab["X"][keys[0]]: continue
        X = np.stack([np.asarray(lab["X"][k][xk], np.float32) for k in keys])
        for s in SEEDS:
            g = f"/home/user/labx/gen/lab/genlab_{cid}_{s}_400_{pm}.pkl"
            if not os.path.exists(g): continue
            L = [tuple(c) for c in pickle.load(open(g, "rb"))["cands"]]; Lj = np.array([[pos_[i] for i in c] for c in L])
            A = np.array([sum(act(i) for i in c) for c in L]); T = sum(X[Lj[:, c]] for c in range(9)).T; k3 = T.mean(0) + 3 * T.std(0); k50 = selc(L, k3, 50)
            if len(k50) < 20: continue
            for nm, ix in PL.items():
                for pts, pay in bds: rows.append(dict(kind=kind, yr=str(lab["date"])[:4], date=str(lab["date"]), seed=s, arm=arm, plan=nm, prize=prize(A[k50[:20]][ix], pts, pay).sum(), cost=60.0))
    return rows
if __name__ == "__main__":
    rows = []
    with Pool(int(os.environ.get("NP", "2"))) as p:
        for r in p.imap_unordered(job, sorted(glob.glob("/home/user/labx/lab_*.pkl"))): rows += r
    df = pd.DataFrame(rows); df.to_pickle("/home/user/q182/q430.pkl")
    have = df.groupby(["arm", "seed"]).date.apply(set)
    for (kd, y), g in df.groupby(["kind", "yr"]):
        arms = sorted(g.arm.unique()); common = set.intersection(*[set(g[g.arm == a].date) for a in arms])
        h = g[g.date.isin(common)]
        print(f"{kd} {y} (slates with all of {arms}: {len(common)}): " + " | ".join(f"{a} {pl} {q.prize.sum()/q.cost.sum()-1:+.0%} (w/o best slate {(lambda t: (t.p.sum()-t.p.max())/(t.c.sum()-t.c[t.p.idxmax()])-1)(q.groupby('date').agg(p=('prize','sum'),c=('cost','sum'))):+.0%})" for (a, pl), q in h.groupby(["arm", "plan"])))
    df = df[df.yr.isin(["2024", "2025"])]; T = df.groupby(["arm", "seed", "yr", "plan"]).apply(lambda q: q.prize.sum() / q.cost.sum() - 1).unstack("plan")
    T["t38-dist"] = T["t3x4+8"] - T["top20"]; T["deep-t38"] = T["deep"] - T["t3x4+8"]; print((100 * T).round(0).to_string())
    print((100 * T.groupby("arm")[["t38-dist", "deep-t38"]].agg(["mean", "min", "max"])).round(0).to_string())
