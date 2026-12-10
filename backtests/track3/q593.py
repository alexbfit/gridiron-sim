"""Q593 (track 3; run from backtests/roadmap of branch claude/project-thread-66d4gc, it imports q279 / q592 / q601): oracle split. Is the top-end gain from better means in team ENVIRONMENT or in player SHARES?
q601 frame (props means rescaled onto the 10k draws_b t1-t3, avg pools seeds 7-19, select on one set, biggest $3 20-max board, per-entry
prizes via q279.prize, metrics via q601.mets). Means mu = (1-a) props + a target, a in .05/.10, targets:
  F (full oracle) = actual DK points;  E (environment) = projected share x ACTUAL team total;  S (share) = actual share x PROJECTED team total,
where team total = sum over the team's non-DST lab players (props for projected, actual for actual) and share = player / team total.
DST keeps its props mean in E and S (its actual in F). Base = a 0. Arms: t3x4+8, q4, g1.0, k3d20 (q592.arms)."""
import os, glob, pickle, numpy as np, pandas as pd
from multiprocessing import Pool
from q279 import board, d
from q592 import arms as base_arms, SEEDS
from q601 import mets
OUT = "/mnt/project-files/research/q593"; AS = (.05, .10)
def job(f):
    pf = f"/home/user/q182/q593parts/{os.path.basename(f)}"
    if os.path.exists(pf): return pickle.load(open(pf, "rb"))
    lab = pickle.load(open(f, "rb")); rows = []; dd, pdir = "/home/user/q516/draws_b", "/home/user/t375p/pools"
    cid = str(lab["cid"]); P = lab["P"]; keys = list(P); pos_ = {k: j for j, k in enumerate(keys)}; me = d[d.contest_id == cid]
    if not len(me) or not os.path.exists(f"{dd}/draws_{cid}.npz"): return rows
    z = np.load(f"{dd}/draws_{cid}.npz")
    rooms = d[(d.slate_id == me.slate_id.iloc[0]) & (d.max_per_user == 20) & (d.entry_fee == 3)]
    bds = sorted([b for b in (board(c) for c in rooms.contest_id) if len(b[0]) >= 100], key=lambda b: -len(b[0]))
    if not bds: return rows
    pts, pay = bds[0]
    act = np.array([(P[k].get("act_fix") if P[k].get("act_fix") is not None else P[k]["act"]) or 0 for k in keys], float)
    pm = np.array([float(np.mean(lab["X"][k]["props"])) for k in keys]); team = np.array([P[k]["team"] for k in keys]); dst = np.array([P[k]["pos"] == "DST" for k in keys])
    PT = {t: pm[(team == t) & ~dst].sum() for t in set(team)}; AT = {t: act[(team == t) & ~dst].sum() for t in set(team)}
    pt = np.array([PT[t] for t in team]); at = np.array([AT[t] for t in team])
    tg = {"F": act, "E": np.where(dst, pm, pm / np.maximum(pt, 1e-6) * at), "S": np.where(dst, pm, act / np.maximum(at, 1e-6) * pt)}
    MU = {("base", 0.0): pm}
    for k, t in tg.items():
        for a in AS: MU[(k, a)] = (1 - a) * pm + a * t
    for s in SEEDS:
        g = f"{pdir}/genlab_{cid}_{s}_400_avg.pkl"
        if not os.path.exists(g): continue
        L = [tuple(c) for c in pickle.load(open(g, "rb"))["cands"]]; Lj = np.array([[pos_[i] for i in c] for c in L]); A = act[Lj].sum(1)
        for dn in ("t1", "t2", "t3"):
            Xd = z[dn].T.astype(np.float32); sc = 1 / np.maximum(Xd.mean(1), 1e-6)
            for (k, a), mu in MU.items():
                X = Xd * (np.maximum(mu, .1) * sc)[:, None]; T = X[Lj].sum(1).T
                for arm, ix in base_arms(L, T, P).items():
                    m = mets(A[ix], pts, pay); m.pop("pz", None)
                    rows.append(dict(yr=str(lab["date"])[:4], date=str(lab["date"])[:10], cid=cid, seed=s, draw=dn, tgt=k, a=a, arm=arm, **m))
    os.makedirs(os.path.dirname(pf), exist_ok=True); pickle.dump(rows, open(pf, "wb")); return rows
if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True); rows = []
    with Pool(int(os.environ.get("NW", 4))) as p:
        for r in p.imap_unordered(job, sorted(glob.glob("/home/user/t375b/labs/lab_*.pkl"))): rows += r; print(len(rows), flush=True)
    pd.DataFrame(rows).to_pickle(f"{OUT}/q593_lab.pkl"); print("rows", len(rows))
