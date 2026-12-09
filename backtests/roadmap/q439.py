"""Q439: Early Only, ranking-draw confound check on avg pools. Arms: ss (Early own SS draws), sm (main-lab SS draws = ss_on_main), pp (main-lab props = sm rescaled), mx, pp_on_ss (Early own SS draws rescaled per player by pp/sm mean). Old: Q421: q400 with every arm on the avg (SS-generated) pools and only the k3 ranking draws changed (q412-style), Sun-Mon only, per seed. Old doc: Q400: Early Only $3 20-max rooms under different projection means. Arms: ss (existing seed pools 'avg' = SS draws), pp (props from the same-date main lab), mx (50/50), bl (2026 live blend). Pool and k3 ranking both use the arm's draws; actual points are the same. argv seeds."""
import os, sys, glob, pickle, numpy as np, pandas as pd
from multiprocessing import Pool
from q279 import selc, board, prize, d
SEEDS = [int(x) for x in sys.argv[1].split(",")]; ARMS = {"ss": ("avg", "ss"), "sm": ("avg", "sm"), "pp": ("avg", "pp"), "mx": ("avg", "mx"), "pp_on_ss": ("avg", "pp_on_ss")}
I = np.arange(20); PL = {"top20": I, "t3x4+8": np.r_[np.tile(I[:3], 4), I[3:11]]}
def job(f):
    lab = pickle.load(open(f, "rb")); rows = []
    kind = "early" if "Early" in lab.get("kind", "") and lab.get("q400") else None
    if kind is None: return rows
    cid = str(lab["cid"]); P = lab["P"]; keys = list(P); pos_ = {k: j for j, k in enumerate(keys)}; me = d[d.contest_id == cid]
    if not len(me): return rows
    rooms = d[(d.slate_id == me.slate_id.iloc[0]) & (d.max_per_user == 20) & (d.entry_fee == 3)]; bds = [b for b in (board(c) for c in rooms.contest_id) if len(b[0]) >= 100]
    act = lambda i: (P[i].get("act_fix") if P[i].get("act_fix") is not None else P[i]["act"]) or 0
    for arm, (pm, xk) in ARMS.items():
        if xk == "pp_on_ss": X = np.stack([np.asarray(lab["X"][k]["ss"], np.float32) * (float(np.mean(lab["X"][k]["pp"])) / max(float(np.mean(lab["X"][k]["sm"])), 1e-6)) for k in keys])
        elif xk not in lab["X"][keys[0]]: continue
        else: X = np.stack([np.asarray(lab["X"][k][xk], np.float32) for k in keys])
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
    df = pd.DataFrame(rows); df.to_pickle("/home/user/q182/q439.pkl")
    have = df.groupby(["arm", "seed"]).date.apply(set)
    for (kd, y), g in df.groupby(["kind", "yr"]):
        arms = sorted(g.arm.unique()); common = set.intersection(*[set(g[g.arm == a].date) for a in arms])
        h = g[g.date.isin(common)]
        print(f"{kd} {y} (slates with all of {arms}: {len(common)}): " + " | ".join(f"{a} {pl} {q.prize.sum()/q.cost.sum()-1:+.0%} (w/o best slate {(lambda t: (t.p.sum()-t.p.max())/(t.c.sum()-t.c[t.p.idxmax()])-1)(q.groupby('date').agg(p=('prize','sum'),c=('cost','sum'))):+.0%})" for (a, pl), q in h.groupby(["arm", "plan"])))
    for (y, s), g in df[df.plan == "t3x4+8"].groupby(["yr", "seed"]):
        print(f"{y} seed {s}: " + " | ".join(f"{a} {q.prize.sum()/q.cost.sum()-1:+.0%} (w/o best {(lambda t: (t.p.sum()-t.p.max())/(t.c.sum()-t.c[t.p.idxmax()])-1)(q.groupby('date').agg(p=('prize','sum'),c=('cost','sum'))):+.0%}, n {q.date.nunique()})" for a, q in g.groupby("arm")))
