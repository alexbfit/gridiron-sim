"""Q408b: game-leverage rule on the main T3-75 labs. Top-2 Vegas-total games; 'lo' = the one with the lower pre-lock own sum (lab P own). Arms on the k3 kept 50 (rank order):
base = t3x4+8 from #1-#11; lev3 = the top 3 become the best 3 lineups featuring lo (4+ players), rest #4-11 of what's left; lev20 = distinct 20 with lo-featured lineups moved first (half the 20 max).
Graded in the slate's real $3 20-max rooms (q279 merge-and-pay) + top-1% hits vs the Milly. argv seeds."""
import os, sys, glob, pickle, numpy as np, pandas as pd
from multiprocessing import Pool
from q279 import selc, board, prize, d
SEEDS = [int(x) for x in sys.argv[1].split(",")]
SC = pd.read_csv("/mnt/project-files/research/pbpsim/game_scripts_t375.csv"); SCR = {(r.date, r.game): r.p_shoot55 for r in SC.itertuples()}; NF = {"LAR": "LA"}
gm = pd.read_csv("/home/user/ext/games.csv"); FIX = {"LA": "LAR"}; TOT = {}
for r in gm.itertuples():
    for t in (r.home_team, r.away_team): TOT[(r.gameday, FIX.get(t, t))] = r.total_line
def job(f):
    lab = pickle.load(open(f, "rb")); cid = str(lab["cid"]); P = lab["P"]; keys = list(P); pos_ = {k: j for j, k in enumerate(keys)}; rows = []; date = str(lab["date"])[:10]
    me = d[d.contest_id == cid]
    if not len(me): return rows
    rooms = d[(d.slate_id == me.slate_id.iloc[0]) & (d.max_per_user == 20) & (d.entry_fee == 3)]; bds = [b for b in (board(c) for c in rooms.contest_id) if len(b[0]) >= 100]
    games = sorted({p["game"] for p in P.values()}); T = {}
    for g in games:
        pp_ = next(p for p in P.values() if p["game"] == g); v = SCR.get((date, "-".join(sorted([NF.get(pp_["team"], pp_["team"]), NF.get(pp_["opp"], pp_["opp"])]))))
        if v == v and v is not None: T[g] = v
    if len(T) < 4: return rows
    g1, g2 = sorted(T, key=lambda g: -T[g])[:2]; own = {g: sum((p["own"] or 0) for p in P.values() if p["game"] == g) for g in (g1, g2)}; lo = min(own, key=own.get)
    X = np.stack([np.asarray(lab["X"][k]["ss"], np.float32) for k in keys]); act = lambda i: (P[i].get("act_fix") if P[i].get("act_fix") is not None else P[i]["act"]) or 0
    for s in SEEDS:
        g = f"/home/user/t375p/pools/genlab_{cid}_{s}_400_avg.pkl"
        if not os.path.exists(g): continue
        L = [tuple(c) for c in pickle.load(open(g, "rb"))["cands"]]; Lj = np.array([[pos_[i] for i in c] for c in L])
        A = np.array([sum(act(i) for i in c) for c in L]); T3 = sum(X[Lj[:, c]] for c in range(9)).T; k3 = T3.mean(0) + 3 * T3.std(0); k50 = list(selc(L, k3, 50))
        if len(k50) < 20: continue
        flo = [sum(P[i]["game"] == lo for i in L[j]) >= 4 for j in k50]
        base = k50[:3] * 4 + k50[3:11]
        lt = [j for j, fl in zip(k50, flo) if fl][:3]; rest = [j for j in k50 if j not in lt]; lt = lt + rest[:3 - len(lt)]; rest = [j for j in k50 if j not in lt]
        lev3 = lt * 4 + rest[:8]
        l20 = [j for j, fl in zip(k50, flo) if fl][:10]; l20 = l20 + [j for j in k50 if j not in l20][:20 - len(l20)]
        for nm, ix in (("base", base), ("lev3", lev3), ("top20", k50[:20]), ("lev20", l20)):
            a = A[ix]
            rows.append(dict(yr=date[:4], date=date, seed=s, arm=nm, nlo=int(sum(flo[:20])), h1=int((np.unique(A[list(dict.fromkeys(ix))]) >= lab["top1"]).sum()), prize=sum(prize(a, *b).sum() for b in bds), cost=60.0 * len(bds)))
    return rows
if __name__ == "__main__":
    rows = []
    with Pool(2) as p:
        for r in p.imap_unordered(job, sorted(glob.glob("/home/user/t375b/labs/lab_*.pkl"))): rows += r
    df = pd.DataFrame(rows); df.to_pickle("/home/user/q182/q414c.pkl")
    print("lo-featured lineups in the k3 top 20 (mean):", round(df[df.arm == "base"].nlo.mean(), 1))
    for y, g in df.groupby("yr"):
        print(y, " | ".join(f"{a} ROI {h.prize.sum()/h.cost.sum()-1:+.0%} hits {h.h1.mean():.2f} seeds " + str([int(round(100*(q.prize.sum()/q.cost.sum()-1))) for _, q in h.groupby('seed')]) for a, h in g.groupby("arm")))
