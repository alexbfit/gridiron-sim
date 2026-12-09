"""Q429: pick effect of PR 17 (props weight .55 -> .85). Live 2026 pools wk 4-13, seeds 7/11/13 (k3 + 35%).
Propped players' draws rescaled to w*props_rbadj + (1-w)*sim, where sim is backed out of the live .55 blend (as in
research/projections/rr.py). Metrics: top5, top-1% and top-0.1% hits at n150/n50/n20 (every other)/p20 (t3x4+8), fit wk 4-8 / hold 9-13."""
import os, sys, csv, pickle, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import *  # noqa
sys.path.insert(0, "/home/user/gridiron-sim/jobs"); from common import norm_name
ARMS = (.55, .70, .85, 1.0)
G = pd.read_csv("/home/user/nfv/games.csv"); G = G[G.season == 2026]
out = {}
for W in range(4, 14):
    b, P, M = week(W); ext = {}
    f = f"{C}/ext_{W}_7.csv"
    if os.path.exists(f):
        for r in csv.DictReader(open(f)): ext[(norm_name(r["Name"]), r["Team"])] = float(r["Proj"])
    else:
        g = G[G.week == W]; imp = {}
        for x in g.itertuples(): imp[x.home_team] = x.total_line / 2 + x.spread_line / 2; imp[x.away_team] = x.total_line / 2 - x.spread_line / 2
        for p in P.values():
            if p.get("props"):
                fr = min(1.15, max(.85, 1 + .0115 * (imp.get({"LAR": "LA"}.get(p["team"], p["team"]), 22.5) - 22.5))) if p["pos"] == "RB" else 1
                ext[(norm_name(p["name"]), p["team"])] = p["props"] * fr
    Ms = {}
    for w in ARMS:
        X = {}
        for i in M:
            p = P[i]; e = ext.get((norm_name(p["name"]), p["team"])); m = float(np.mean(M[i]))
            if e is not None and m > .3:
                sim = max((m - .55 * e) / .45, 0); t = w * e + (1 - w) * sim; X[i] = M[i] * np.float32(t / m)
            else: X[i] = M[i]
        Ms[w] = X
    for s in SEEDS:
        try: L = live(W, s, M)
        except FileNotFoundError: continue
        A = act(L, P)
        for w in ARMS:
            T = tot(L, Ms[w]); k3 = T.mean(0) + 3 * T.std(0)
            for N in (150, 50):
                kept = select(L, k3, N); ka = A[kept]
                sets = {150: ka} if N == 150 else {50: ka, 20: ka[0:40:2], "p20": np.r_[np.repeat(ka[:3], 4), ka[3:11]]}
                for n_, x in sets.items():
                    bb = BARS.get(W, {})
                    out[(W, s, n_, w)] = (float(np.sort(x)[-5:].mean()), int((x >= bb.get("top1", 1e9)).sum()), int((x >= bb.get("top01", 1e9)).sum()))
    print(W, flush=True)
pickle.dump(out, open("/home/user/q429.pkl", "wb"))
for N in (150, 50, 20, "p20"):
    for lab, ws in (("wk4-8", range(4, 9)), ("hold9-13", range(9, 14)), ("all", range(4, 14))):
        ks = sorted({(W, s) for (W, s, n_, w) in out if n_ == N and W in ws})
        row = []
        for w in ARMS[1:]:
            dd = np.array([out[(W, s, N, w)][0] - out[(W, s, N, .55)][0] for W, s in ks])
            h = sum(out[(W, s, N, w)][1] for W, s in ks); h0 = sum(out[(W, s, N, .55)][1] for W, s in ks)
            g = sum(out[(W, s, N, w)][2] for W, s in ks); g0 = sum(out[(W, s, N, .55)][2] for W, s in ks)
            row.append(f"w{w:.2f}: top5 {dd.mean():+.2f} (t {dd.mean()/(dd.std(ddof=1)/np.sqrt(len(dd))+1e-9):+.1f}) 1% {h}v{h0} .1% {g}v{g0}")
        print(f"n{N} {lab:8s} (n {len(ks)}) | " + " | ".join(row))
