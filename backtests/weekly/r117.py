"""Round 117 (Q101): how likely did the sim think the real winners were? For each field week: the real top-10 lineups (standings,
fully matched) scored on the stored seed-7 matrix: mean, sd, k3, the k3 rank among the live candidates (seed 7), P(sim score >=
that week's 1st-place total), vs the same for our best kept lineup and the kept top 20. Also: are the winners' 9 players all
in our candidate pool, and how many of the winners' players are in our kept 50."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'harness'))
import paths, collections, json
import numpy as np
from lib import load_week, field_lineups, BARS, apply_real_points
for W in sorted(BARS):
    base, pools, P, M, S, draws = load_week(W); apply_real_points(W, P)
    top = field_lineups(W, P, n=0, top=10)
    C = base['cands']; T = np.stack([sum(draws(i) for i in L) for L in C]); k3 = T.mean(1) + 3 * T.std(1); first = BARS[W]['first']
    kept = [C[k] if not isinstance(k, list) else k for k in base['kept']]; Tk = np.stack([sum(draws(i) for i in L) for L in kept])
    inc = collections.Counter(i for L in C for i in L); ink = collections.Counter(i for L in kept for i in L)
    out = []
    for ids, pts, rk in top[:10]:
        x = sum(draws(i) for i in ids); kk = x.mean() + 3 * x.std()
        out.append((rk, pts, x.mean(), x.std(), kk, int((k3 > kk).sum()) + 1, float((x >= first).mean()), sum(1 for i in ids if inc[i]), sum(1 for i in ids if ink[i])))
    o = np.array(out); kb = Tk.mean(1) + 3 * Tk.std(1)
    print(f"wk{W:2} 1st {first:.1f} | real top10: sim mean {o[:,2].mean():.1f} sd {o[:,3].mean():.1f} k3 {o[:,4].mean():.1f} k3-rank among {len(C)} cands med {int(np.median(o[:,5]))} | P(>=1st) {o[:,6].mean():.4f} | players in our cands {o[:,7].mean():.1f}/9, in kept50 {o[:,8].mean():.1f}/9 | our kept50: mean {Tk.mean():.1f} k3 med {np.median(kb):.1f} P(>=1st) avg {(Tk >= first).mean():.4f} max {(Tk >= first).mean(1).max():.4f}", flush=True)
