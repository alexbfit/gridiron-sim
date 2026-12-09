"""Q314 v2 of Q304: world means = proj + S*B*gap (gap = field own-vs-proj residual from q314a, B = 2024 pooled slope 1.06 pts per unit), donor residuals net of B*gap. argv: S W. Q304 (researcher): lower-variance room metric. For each lab Sunday, 200 outcome worlds: each game's players get proj + residual of the
same role (team side, pos, rank-in-team by proj) from a random donor game drawn from 2024 lab Sundays (other dates), so team/game residual
blocks keep their correlation. Our lineups (seeds 7-19, live20 / t3x4+8 / top4x5) are scored against a 20K subsample of the REAL Milly field
lineups under the same world, mapped to the Sunday's biggest $3 20-max room size and payouts (q145 merge-and-pay). Expected ROI per arm."""
import os, sys, glob, pickle, numpy as np, pandas as pd
from multiprocessing import Pool
sys.path.insert(0, "../sabersim"); import ssload
from q279 import selc, board, prize, d
S = 0.0; LAM = float(sys.argv[1]); W = int(sys.argv[2]); B_ = 1.06
GA = pd.read_pickle("/home/user/q182/q314a.pkl").set_index(["date", "i"]).gap.to_dict()
I = np.arange(20); PL = {"live20": I, "t3x4+8": np.r_[np.tile(I[:3], 4), I[3:11]], "top4x5": np.tile(I[:4], 5)}
FILES = sorted(glob.glob("/home/user/t375b/labs/lab_*.pkl"))
def roles(P):
    act = lambda i: (P[i].get("act_fix") if P[i].get("act_fix") is not None else P[i]["act"]) or 0
    R = {}
    for i, p in P.items():
        rk = sum(1 for j, q in P.items() if q["team"] == p["team"] and q["pos"] == p["pos"] and q["proj"] > p["proj"])
        R[i] = (p["game"], p["team"], p["pos"], min(rk, 3))
    return R, act
DON = []  # (date, {(side, pos, rk): resid}) per 2024 game, side 0/1
for f in FILES:
    lab = pickle.load(open(f, "rb"))
    if not str(lab["date"]).startswith("2024"): continue
    P = lab["P"]; R, act = roles(P); games = {}
    for i, (g, t, pos, rk) in R.items(): games.setdefault(g, {}).setdefault(t, {})[(pos, rk)] = act(i) - P[i]["proj"] - B_ * GA.get((str(lab["date"]), i), 0.0)
    for g, tm in games.items():
        if len(tm) == 2: DON.append((str(lab["date"]), list(tm.values())))
def job(f):
    lab = pickle.load(open(f, "rb")); cid = str(lab["cid"]); P = lab["P"]; keys = list(P); pos_ = {k: j for j, k in enumerate(keys)}; rows = []
    me = d[d.contest_id == cid]
    if not len(me): return rows
    rooms = d[(d.slate_id == me.slate_id.iloc[0]) & (d.max_per_user == 20) & (d.entry_fee == 3)]
    bds = [board(c) for c in rooms.contest_id]; bds = [b for b in bds if len(b[0]) >= 100]
    if not bds: return rows
    rp = max(bds, key=lambda b: len(b[0]))[1]; NR = len(rp)
    z = ssload.field(next(r for r in ssload.index() if r["contest_id"] == cid)); rng = np.random.default_rng(int(cid) % 2**31)
    Fp = z["P"][rng.choice(len(z["P"]), min(20000, len(z["P"])), replace=False)]; npl = len(z["pl"])
    R, act = roles(P); date = str(lab["date"]); don = [x for x in DON if x[0] != date]
    games = sorted({R[i][0] for i in R}); teams = {g: sorted({R[i][1] for i in R if R[i][0] == g}) for g in games}
    proj = np.zeros(npl); 
    for i in P: proj[i] = P[i]["proj"]
    mu = proj.copy()
    for i in P: mu[i] += S * B_ * GA.get((date, i), 0.0)
    X = np.stack([np.asarray(lab["X"][k]["ss"], np.float32) for k in keys])
    sets = {}
    for s in (7, 11, 13, 17, 19):
        g = f"/home/user/t375p/pools/genlab_{cid}_{s}_400_avg.pkl"
        if not os.path.exists(g): continue
        L = [tuple(c) for c in pickle.load(open(g, "rb"))["cands"]]; Lj = np.array([[pos_[i] for i in c] for c in L])
        T = sum(X[Lj[:, c]] for c in range(9)).T; k3 = T.mean(0) + 3 * T.std(0); live = selc(L, k3, 50)[0:40:2]
        Lv = np.array([list(L[j]) for j in live])
        for nm, ix in PL.items(): sets[(s, nm)] = Lv[ix]
    for w in range(W):
        v = proj.copy()
        for gm in games:
            dn = don[rng.integers(len(don))][1]; o = rng.integers(2); dn2 = don[rng.integers(len(don))][1]; o2 = rng.integers(2)
            for side, t in enumerate(teams[gm]):
                src = dn[(side + o) % 2]; src2 = dn2[(side + o2) % 2]
                for i in R:
                    if R[i][1] == t: v[i] = max(mu[i] + src.get(R[i][2:], 0.0) + LAM * src2.get(R[i][2:], 0.0), -4 if R[i][2] == "DST" else 0)
        fs = np.sort(v[Fp].sum(1))[::-1]; pts = np.quantile(fs, np.linspace(1, 0, NR))
        for (s, nm), Lv in sets.items():
            sc = v[Lv].sum(1); rows.append(dict(yr=date[:4], date=date, w=w, seed=s, arm=nm, prize=prize(sc, pts, rp).sum(), cost=60.0, hit1=(sc >= np.quantile(fs, .99)).sum(), gap=sc.mean() - fs.mean(), cut=np.quantile(fs, .99) - fs.mean(), fsd=fs.std(), osd=sc.std()))
    return rows
if __name__ == "__main__":
    rows = []
    with Pool(4) as p:
        for r in p.imap_unordered(job, FILES): rows += r; print(len(rows), flush=True)
    df = pd.DataFrame(rows); df.to_pickle(f"/home/user/q182/q314n_{LAM:g}.pkl"); print(df[df.arm=="live20"].groupby("yr")[["hit1","gap","cut","fsd","osd"]].mean().round(2))
    for y, g in df.groupby("yr"):
        S = g.groupby(["date", "seed", "arm"]).prize.mean().unstack()  # expected prize per Sunday-seed
        for nm in PL:
            r = S[nm].sum() / (60 * len(S)) - 1; seedr = (S[nm].groupby(level=1).sum() / (60 * S[nm].groupby(level=1).size()) - 1)
            dd = (S[nm] - S["live20"]).groupby(level=0).mean()
            print(f"{y} {nm:7} E[ROI] {r:+.1%}  seed range {seedr.min():+.1%}..{seedr.max():+.1%}  diff vs live20 per Sunday mean ${dd.mean():+.2f} se ${dd.std()/np.sqrt(len(dd)):.2f}")
