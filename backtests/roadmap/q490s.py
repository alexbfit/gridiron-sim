"""Q490 sizing input (was q491): the Sun-Mon t3x4+8 entered in the same weekend's Thu-Mon $3 20-max room (a NOTNF Thu-Mon lineup is a Sun-Mon lineup). Sun-Mon ppfix ranking on Sun-Mon avg pools, 3 draws x seeds;
actual points from the Sun-Mon lab, graded on the Thu-Mon board (Thu-Mon lab date + 3 days = Sun-Mon date). Also the same Sun-Mon 20 in its own Sun-Mon room, for the per-Sunday correlation."""
import os, glob, pickle, datetime as dt, numpy as np, pandas as pd
from q279 import selc, board, prize, d
from q424 import pct
SEEDS = [int(x) for x in os.environ.get("SEEDS", "7,11,13").split(",")]; I = np.arange(20); T38 = np.r_[np.tile(I[:3], 4), I[3:11]]
TM = {}
for f in glob.glob("/home/user/labp/lab_*.pkl"):
    l = pickle.load(open(f, "rb"))
    if l.get("q435") is not None: TM[(dt.date.fromisoformat(str(l["date"])[:10]) + dt.timedelta(days=3)).isoformat()] = str(l["cid"])
rows = []
for f in sorted(glob.glob("/home/user/labx/lab_*.pkl")):
    lab = pickle.load(open(f, "rb"))
    if not (lab.get("q400") and "Sun-Mon" in lab["kind"]): continue
    sun = str(lab["date"])[:10]
    if sun not in TM: continue
    cid = str(lab["cid"]); P = lab["P"]; keys = list(P); pos_ = {k: j for j, k in enumerate(keys)}
    act = lambda i: (P[i].get("act_fix") if P[i].get("act_fix") is not None else P[i]["act"]) or 0
    ms = d[d.contest_id == cid]; mt = d[d.contest_id == TM[sun]]
    B = {"sunmon": [board(c) for c in d[(d.slate_id == ms.slate_id.iloc[0]) & (d.max_per_user == 20) & (d.entry_fee == 3)].contest_id],
         "thumon": [board(c) for c in d[(d.slate_id == mt.slate_id.iloc[0]) & (d.max_per_user == 20) & (d.entry_fee == 3)].contest_id]}
    z = np.load(f"/mnt/project-files/research/labx/draws/draws_{cid}.npz"); X0 = np.stack([np.asarray(lab["X"][k]["ss"], np.float32) for k in keys]); ssm = X0.mean(1)
    ppm = np.array([float(np.mean(lab["X"][k]["pp"])) for k in keys]); posv = np.array([P[k]["pos"] for k in keys])
    unm = np.array([np.array_equal(np.asarray(lab["X"][k]["sm"]), np.asarray(lab["X"][k]["ss"])) for k in keys]); PF = {"QB": .95, "RB": .80, "WR": .90, "TE": .90}
    tgt = np.where(unm, ssm * np.array([PF.get(q, 1.0) for q in posv]), ppm)
    for s in SEEDS:
        g = f"/home/user/labx/gen/lab/genlab_{cid}_{s}_400_avg.pkl"
        if not os.path.exists(g): continue
        L = [tuple(c) for c in pickle.load(open(g, "rb"))["cands"]]; Lj = np.array([[pos_[i] for i in c] for c in L]); A = np.array([sum(act(i) for i in c) for c in L])
        for dn, Xd in (("d0", X0), ("d1", z["ss2"].T.astype(np.float32)), ("d2", z["ss3"].T.astype(np.float32))):
            X = Xd * (tgt / np.maximum(Xd.mean(1), 1e-6))[:, None]; T = sum(X[Lj[:, c]] for c in range(9)).T; k50 = selc(L, T.mean(0) + 3 * T.std(0), 50); a = A[np.array(k50[:20])][T38]
            for room, bl in B.items():
                for pts, pay in bl: rows.append(dict(yr=sun[:4], date=sun, seed=s, draw=dn, room=room, prize=prize(a, pts, pay).sum(), cost=60., mp=pct(a, pts).mean()))
df = pd.DataFrame(rows); df.to_pickle("/home/user/q182/q490s.pkl"); df = df[df.yr.isin(["2024", "2025"])]
for room, g in df.groupby("room"):
    t = g.groupby("date").agg(p=("prize", "sum"), c=("cost", "sum"))
    print(f"{room}: " + " ".join(f"{y} {q.prize.sum()/q.cost.sum()-1:+.0%}" for y, q in g.groupby("yr")) + f" pooled {t.p.sum()/t.c.sum()-1:+.0%} (w/o best {(t.p.sum()-t.p.max())/(t.c.sum()-t.c[t.p.idxmax()])-1:+.0%}) pct {g.mp.mean():.3f} slates {len(t)} | draws " + " ".join(f"{q.prize.sum()/q.cost.sum()-1:+.0%}" for _, q in g.groupby("draw")))
w = df.groupby(["date", "seed", "draw", "room"]).apply(lambda q: q.prize.sum() / q.cost.sum()).unstack("room"); print("per-Sunday corr of room multiples:", round(w.corr().iloc[0, 1], 2))
