"""Q582: forecast the real 10th-place score of the big PA before lock. Per slate: real 10th (biggest $3 20-max board), E[pool max] (t of g1.0 on the
seed-7 pool, props-rescaled 10k t1), sum of the top-N projected means by position slot (best DK lineup by props mean, greedy), pool max mean,
max / mean game total (nflverse total_line), games, field size. Fit on one year, score on the other (and 2026 wk 4-13 from live pools + as-of sims)."""
import os, glob, pickle, gzip, json, numpy as np, pandas as pd
from q279 import board, d
G = pd.read_csv("/home/user/ext_dl/games.csv", usecols=["gameday", "home_team", "away_team", "total_line"]); NT = lambda t: {"LA": "LAR", "JAC": "JAX", "WSH": "WAS"}.get(t, t)
def feats(day, games, Lmean, T):
    gd = G[G.gameday == day]; tot = {frozenset((NT(r.home_team), NT(r.away_team))): r.total_line for r in gd.itertuples()}
    tl = [tot.get(g) for g in games if tot.get(g) is not None]
    return dict(emax=float(T.max(1).mean()), poolmax=float(Lmean.max()), top10mean=float(np.sort(Lmean)[-10:].mean()), maxtot=max(tl) if tl else np.nan,
                meantot=float(np.mean(tl)) if tl else np.nan, ngames=len(games), p99=float(np.quantile(T.max(1), .99)))
rows = []
for f in sorted(glob.glob("/home/user/t375b/labs/lab_*.pkl")):
    lab = pickle.load(open(f, "rb")); cid = str(lab["cid"]); P = lab["P"]; keys = list(P); pos_ = {k: j for j, k in enumerate(keys)}; me = d[d.contest_id == cid]
    fz = f"/home/user/q516/draws_b/draws_{cid}.npz"; g = f"/home/user/t375p/pools/genlab_{cid}_7_400_avg.pkl"
    if not len(me) or not os.path.exists(fz) or not os.path.exists(g): continue
    rooms = d[(d.slate_id == me.slate_id.iloc[0]) & (d.max_per_user == 20) & (d.entry_fee == 3)]
    bds = sorted([b for b in (board(c) for c in rooms.contest_id) if len(b[0]) >= 100], key=lambda b: -len(b[0]))
    if not bds: continue
    pts = bds[0][0]; mu = np.array([float(np.mean(lab["X"][k]["props"])) for k in keys])
    Xd = np.load(fz)["t1"].T.astype(np.float32); X = Xd * (mu / np.maximum(Xd.mean(1), 1e-6))[:, None]
    L = [tuple(c) for c in pickle.load(open(g, "rb"))["cands"]]; Lj = np.array([[pos_[i] for i in c] for c in L]); T = X[Lj].sum(1).T
    games = {frozenset(NT(t) for t in P[k]["game"].split("_")) for k in keys}
    rows.append(dict(src="lab", yr=str(lab["date"])[:4], slate=str(lab["date"])[:10], n=len(pts), tenth=pts[9], first=pts[0], **feats(str(lab["date"])[:10], games, mu[Lj].sum(1), T)))
C = "/home/user/gridiron-sim/backtests/cache/weekly"
import q563e_boards as qb
for w in range(4, 14):
    pts = qb.board(w); p7 = pickle.load(open(f"{C}/pool_{w}_7.pkl", "rb")); Pl = p7["players"]
    z = json.load(gzip.open(f"/home/user/q555r/sim_{w}.json.gz")); M = {str(p): np.asarray(s, np.float32) for p, s in zip(z["players"], z["scores"])}; nd = len(next(iter(M.values())))
    L = [tuple(c) for c in p7["cands"]]; T = np.stack([sum(M[i] if i in M else np.full(nd, Pl[i]["proj"], np.float32) for i in c) for c in L], 1)
    Lm = np.array([sum(Pl[i]["proj"] for i in c) for c in L]); games = {frozenset(Pl[i]["game"].split("_")[2:]) for i in Pl}
    day = str(pd.Timestamp("2026-09-13") + pd.Timedelta(weeks=w - 1))[:10]
    rows.append(dict(src="2026", yr="2026", slate=f"wk{w}", n=len(pts), tenth=pts[9], first=pts[0], **feats(day, games, Lm, T)))
df = pd.DataFrame(rows); df.to_pickle("/home/user/q182/q582.pkl"); pd.set_option("display.width", 220)
print(df.round(1).to_string())
F = [["emax"], ["poolmax"], ["top10mean"], ["emax", "maxtot"], ["emax", "ngames"], ["emax", "n"], ["poolmax", "maxtot", "ngames"]]
def fit(tr, cols):
    Xm = np.c_[np.ones(len(tr)), tr[cols].values]; b, *_ = np.linalg.lstsq(Xm, tr.tenth.values, rcond=None); return b
for cols in F:
    out = []
    for trn, tst in (("2024", "2025"), ("2025", "2024"), ("lab", "2026")):
        tr = df[df.src == "lab"] if trn == "lab" else df[df.yr == trn]; te = df[df.yr == tst]
        tr = tr.dropna(subset=cols); te = te.dropna(subset=cols)
        b = fit(tr, cols); pr = np.c_[np.ones(len(te)), te[cols].values] @ b
        out.append(f"{trn}->{tst} MAE {np.mean(np.abs(pr - te.tenth)):.1f} corr {np.corrcoef(pr, te.tenth)[0, 1]:.2f}")
    print(f"{'+'.join(cols):24s} " + " | ".join(out))
print("naive ratio (tenth / emax) by year:", df.groupby("yr").apply(lambda g: (g.tenth / g.emax).mean()).round(3).to_dict())
print("MAE of 'tenth = emax':", df.groupby("yr").apply(lambda g: np.mean(np.abs(g.tenth - g.emax))).round(1).to_dict())
