"""RM25: Q69 (line movement as boom signal) + Q32 (does the market's team total add info beyond the sim?).
Lines: lines_2026.csv (first and last pre-lock spread/total from games_history; spread = home margin).
Team implied pts = t/2 + s/2 (home), t/2 - s/2 (away).
Q69: per player (pool weeks 4-13, salary>=4000 or all), residual act-proj and P(act > own sim p90) by team-implied move bucket.
Q32: team-level regression: actual team fantasy pts (sum of pool players' act) ~ sim team mean + market implied (final)."""
import os, sys, csv, pickle, numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
C = paths.cache("weekly"); D = os.path.dirname(os.path.abspath(__file__))
L = {r["game_id"]: {k: float(v) for k, v in r.items() if k != "game_id"} for r in csv.DictReader(open(f"{D}/lines_2026.csv"))}
def implied(g, team, w):
    x = L[g]; home = g.split("_")[3]; sg = 1 if team == home else -1
    return x[f"t{w}"] / 2 + sg * x[f"s{w}"] / 2
rows, teams = [], []
for W in range(4, 14):
    b = pickle.load(open(f"{C}/pool_{W}_7.pkl", "rb")); P, M = b["players"], b["matrix"]
    T = {}
    for i, p in P.items():
        g = p["game"]
        if g not in L or p["act"] is None: continue
        mv = implied(g, p["team"], 1) - implied(g, p["team"], 0); tm = L[g]["t1"] - L[g]["t0"]
        if i in M:
            d = np.asarray(M[i], float); p90 = np.percentile(d, 90); sm = d.mean()
        else: continue
        if p["proj"] < 3: continue
        rows.append((W, p["pos"], mv, tm, p["act"] - p["proj"], p["act"] > p90, p["proj"], p["act"]))
        k = (W, p["team"], g); t = T.setdefault(k, [0, 0]); t[0] += sm; t[1] += p["act"]
    for (w, tmn, g), (sm, a) in T.items(): teams.append((w, sm, a, implied(g, tmn, 1), implied(g, tmn, 0)))
R = np.array([r[2:6] for r in rows], float); proj = np.array([r[6] for r in rows])
print(f"players n={len(R)}  base resid {R[:,2].mean():+.2f}  beat p90 {R[:,3].mean():.3f}")
for nm, col in (("team implied move", 0), ("game total move", 1)):
    print(f"\n{nm}")
    for lo, hi, lab in ((-99, -1.5, "down<=-1.5"), (-1.5, -0.5, "down"), (-0.5, 0.5, "flat"), (0.5, 1.5, "up"), (1.5, 99, "up>=1.5")):
        m = (R[:, col] > lo) & (R[:, col] <= hi)
        if m.sum(): print(f"  {lab:11s} n={m.sum():5d} resid {R[m,2].mean():+.2f} (se {R[m,2].std()/np.sqrt(m.sum()):.2f})  resid/proj {(R[m,2]/proj[m]).mean():+.3f}  beat p90 {R[m,3].mean():.3f}")
    c = np.corrcoef(R[:, col], R[:, 2])[0, 1]; print(f"  corr(move, resid) {c:+.3f}")
X = np.array(teams, float)
print(f"\nQ32 teams n={len(X)}  corr(sim mean, actual) {np.corrcoef(X[:,1],X[:,2])[0,1]:.3f}  corr(implied, actual) {np.corrcoef(X[:,3],X[:,2])[0,1]:.3f}  corr(sim, implied) {np.corrcoef(X[:,1],X[:,3])[0,1]:.3f}")
from numpy.linalg import lstsq
def fit(cols, tr, te):
    A = np.c_[np.ones(len(X)), X[:, cols]]; b, *_ = lstsq(A[tr], X[tr, 2], rcond=None); e = X[te, 2] - A[te] @ b; return b, np.sqrt((e ** 2).mean())
wk = X[:, 0]
for nm, tr, te in (("in-sample all", wk > 0, wk > 0), ("tune 4-6 -> hold 8,10-13", wk <= 6, (wk == 8) | (wk >= 10))):
    for cols, lab in (([1], "sim"), ([3], "implied"), ([1, 3], "sim+implied"), ([1, 3, 4], "sim+implied+open")):
        b, rm = fit(cols, tr, te); print(f"  {nm:26s} {lab:17s} rmse {rm:.2f} coefs {np.round(b,3)}")
# residual of sim vs implied predicting actual-sim
r = X[:, 3] - np.polyval(np.polyfit(X[:, 1], X[:, 3], 1), X[:, 1])
print(f"  corr(implied-beyond-sim, actual-sim) {np.corrcoef(r, X[:,2]-X[:,1])[0,1]:+.3f}")
# follow-up: is the sim's spread of team means too narrow? slope se + player-level slope act~proj by position
from scipy.stats import linregress
class _O:
    def __init__(s, y, x): r = linregress(x, y); s.params = (r.intercept, r.slope); s.bse = (0, r.stderr)
o = _O(X[:, 2], X[:, 1]); print(f"\nteam slope {o.params[1]:.3f} se {o.bse[1]:.3f}")
for W0, W1 in ((4, 6), (8, 13)):
    m = (wk >= W0) & (wk <= W1); o = _O(X[m, 2], X[m, 1]); print(f"  weeks {W0}-{W1} slope {o.params[1]:.3f} se {o.bse[1]:.3f}")
pos = np.array([r[1] for r in rows]); act = np.array([r[7] for r in rows])
for p in ("QB", "RB", "WR", "TE", "DST"):
    m = pos == p
    if m.sum() > 30: o = _O(act[m], proj[m]); print(f"  player {p} n={m.sum()} slope act~proj {o.params[1]:.3f} se {o.bse[1]:.3f}")
