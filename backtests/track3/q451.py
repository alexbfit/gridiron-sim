"""Q451 / Q452 on 2026 wk 4-13 main (wk 3 ran on SaberSim): does our sim's disagreement with consensus carry signal?
Per player with props: e = props_rbadj, sim = backed out of the live .55 blend, ss = SaberSim main proj, act = DK actual.
Q451: does sim add to props on the hold-out (fit wk 4-8 -> hold 9-13)? Q452: bucket d = (ours - consensus)/sd; does d predict act - consensus
and top-1% inclusion? Ours = live .85 blend."""
import os, sys, csv, glob, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import *  # noqa
sys.path.insert(0, "/home/user/gridiron-sim/jobs"); from common import norm_name
G = pd.read_csv("/home/user/nfv/games.csv"); G2 = G[G.season == 2026]; G2d = pd.to_datetime(G2[G2.weekday == "Sunday"].groupby("week").gameday.min())
SS = {}
for f in glob.glob("/home/user/gridiron-sim/backtests/fields/sabersim/nfl/players/2026-*Main*.csv.gz"):
    dt = os.path.basename(f)[:10]; w = [k for k, v in G2d.items() if v.strftime("%Y-%m-%d") == dt]
    if not w: continue
    for r in pd.read_csv(f).itertuples():
        if r.proj == r.proj: SS[(w[0], norm_name(str(r.name)), r.team)] = float(r.proj)
rows = []
for W in range(4, 14):
    b, P, M = week(W); ext = {}
    f = f"{C}/ext_{W}_7.csv"
    if os.path.exists(f):
        for r in csv.DictReader(open(f)): ext[(norm_name(r["Name"]), r["Team"])] = float(r["Proj"])
    else:
        g = G2[G2.week == W]; imp = {}
        for x in g.itertuples(): imp[x.home_team] = x.total_line / 2 + x.spread_line / 2; imp[x.away_team] = x.total_line / 2 - x.spread_line / 2
        for p in P.values():
            if p.get("props"):
                fr = min(1.15, max(.85, 1 + .0115 * (imp.get({"LAR": "LA"}.get(p["team"], p["team"]), 22.5) - 22.5))) if p["pos"] == "RB" else 1
                ext[(norm_name(p["name"]), p["team"])] = p["props"] * fr
    for i, p in P.items():
        if i not in M or p["pos"] not in ("QB", "RB", "WR", "TE") or p.get("act") is None: continue
        e = ext.get((norm_name(p["name"]), p["team"])); m = float(np.mean(M[i]))
        if e is None or m < 3: continue
        sim = max((m - .55 * e) / .45, 0); ss = SS.get((W, norm_name(p["name"]), p["team"]))
        rows.append(dict(W=W, pos=p["pos"], e=e, sim=sim, ss=ss, sd=float(np.std(M[i])), act=float(p["act"]), salary=p.get("salary")))
D = pd.DataFrame(rows); D["fit"] = D.W <= 8
print(f"n {len(D)} propped skill player-weeks, {D.ss.notna().sum()} with SS")
# Q451
for lab, d in (("fit 4-8", D[D.fit]), ("hold 9-13", D[~D.fit])):
    out = []
    for w in (1.0, .85, .70, .55):
        b_ = w * d.e + (1 - w) * d.sim; out.append(f"w{w:.2f} r {np.corrcoef(b_, d.act)[0,1]:.4f} mae {np.mean(abs(b_ - d.act)):.3f}")
    print(f"Q451 {lab}: " + " | ".join(out))
tr = D[D.fit]; X = np.c_[np.ones(len(tr)), tr.e, tr.sim]; beta = np.linalg.lstsq(X, tr.act, rcond=None)[0]
h = D[~D.fit]; ph = np.c_[np.ones(len(h)), h.e, h.sim] @ beta; b1 = np.polyfit(tr.e, tr.act, 1); p1 = np.polyval(b1, h.e)
print(f"Q451 OLS fit: act = {beta[0]:.2f} + {beta[1]:.3f} props + {beta[2]:.3f} sim -> hold MSE {np.mean((ph-h.act)**2):.2f} vs props-only {np.mean((p1-h.act)**2):.2f}")
# within-position partial: residual of sim on props predicts residual act?
for lab, d in (("fit", D[D.fit]), ("hold", D[~D.fit])):
    dev = d.sim - d.e; print(f"Q451 {lab}: corr(sim - props, act - props) {np.corrcoef(dev, d.act - d.e)[0,1]:+.3f} (n {len(d)})")
# Q452: ours (.85) vs consensus
D["ours"] = .85 * D.e + .15 * D.sim
for cons in ("e", "ss"):
    d = D[D[cons].notna()].copy(); d["z"] = (d.ours - d[cons]) / d.sd.clip(lower=1); d["y"] = d.act - d[cons]
    d["q"] = pd.qcut(d.z, 5, labels=False, duplicates="drop")
    print(f"\nQ452 vs {cons}: corr(z, act - cons) all {np.corrcoef(d.z, d.y)[0,1]:+.3f}  fit {np.corrcoef(d[d.fit].z, d[d.fit].y)[0,1]:+.3f}  hold {np.corrcoef(d[~d.fit].z, d[~d.fit].y)[0,1]:+.3f}")
    print(d.groupby("q").agg(z=("z", "mean"), y=("y", "mean"), n=("y", "size")).round(3).T.to_string())
    if cons == "ss":
        for lab, dd in (("fit", d[d.fit]), ("hold", d[~d.fit])):
            print(f"  {lab}: r(ours, act) {np.corrcoef(dd.ours, dd.act)[0,1]:.4f}  r(ss, act) {np.corrcoef(dd.ss, dd.act)[0,1]:.4f}  r(.5ours+.5ss) {np.corrcoef(.5*dd.ours+.5*dd.ss, dd.act)[0,1]:.4f}")
D.to_pickle("/home/user/q451.pkl")
