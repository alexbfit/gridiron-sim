"""Quarterback-ownership rules on our own candidates (2026-12-05).

The field check (ninerules.py) says quarterbacks really owned 3-10% over-index in the top 1% and those owned 10-20%
under-index. Does keeping our 50 away from the popular quarterbacks help OUR lineups? Same 400 candidates per build,
k3 ranking, usual exposure cap; only the set of allowed quarterbacks changes.
  real_*  uses the contest's real ownership (not knowable before lock: the best case for any ownership feed)
  proj_*  uses our projected ownership (knowable): drop the 1 / 2 / 3 quarterbacks we project as most owned
-> cache/weekly/qbown.json
"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths
OUT = paths.cache('weekly')
import json, math, collections
import numpy as np, pandas as pd
from lib import *
import testbed


def select(cands, key, n=50, cap=18):
    order = np.argsort(-key, kind='mergesort'); c = cap
    while True:
        used, kept = collections.Counter(), []
        for k in order:
            if len(kept) >= n or not np.isfinite(key[k]): break
            if all(used[i] < c for i in cands[k]):
                kept.append(int(k)); used.update(cands[k])
        if len(kept) >= n or c > n: return kept
        c += 1


rows = []
for W in FIELD_WEEKS:
    base, pools, P, M, S, draws = load_week(W); apply_real_points(W, P); b = BARS[W]; real, _ = real_table(W, P)
    act = lambda c: sum(P[i]['act'] or 0 for i in c)
    for seed, pl in sorted(pools.items()):
        cands = pl['cands']; T = totals(cands, draws, S); k3 = T.mean(1) + 3 * T.std(1)
        qb = [next(i for i in c if P[i]['pos'] == 'QB') for c in cands]
        ro = np.array([real.get(q, 0.0) for q in qb]); po = np.array([P[q]['own'] for q in qb])
        rank_proj = {q: r for r, q in enumerate(sorted(set(qb), key=lambda q: -P[q]['own']))}      # 0 = our most-owned QB among the candidates
        pr = np.array([rank_proj[q] for q in qb])
        arms = dict(live=np.ones(len(cands), bool), real_under10=ro < 10, real_3to10=(ro >= 3) & (ro < 10), real_not10to20=~((ro >= 10) & (ro < 20)), real_10plus=ro >= 10,
                    proj_drop1=pr >= 1, proj_drop2=pr >= 2, proj_drop3=pr >= 3, proj_only_top2=pr < 2)
        for arm, ok in arms.items():
            kept = select(cands, np.where(ok, k3, -np.inf))
            if len(kept) < 40: continue                      # not enough candidates left to make the 20 entered
            p = np.array([act(cands[k]) for k in kept])
            for sub, idx in (("all50", slice(0, 50)), ("every_other", testbed.ENTERED)):
                q = p[idx]; rows.append(dict(week=W, seed=seed, arm=arm, sub=sub, n=len(kept), avg=float(q.mean()), best=float(q.max()), gap3=float(q.max() - b['third']),
                                             n_top1=int((q >= b['top1']).sum()), n_top01=int((q >= b['top01']).sum()), qbs=len({qb[k] for k in np.array(kept)[idx]}),
                                             qb_real=float(np.mean([ro[k] for k in np.array(kept)[idx]]))))
    print(W, flush=True)
json.dump(rows, open(f'{OUT}/qbown.json', 'w'))
d = pd.DataFrame(rows)
for sub in ("every_other", "all50"):
    x = d[d['sub'] == sub]; L0 = x[x.arm == 'live']
    print(f"\n== {sub} ==  live: avg {L0.groupby('week').avg.mean().mean():.1f}, QB real own {L0.qb_real.mean():.1f}%, {L0.qbs.mean():.1f} QBs")
    print(f"{'arm':16s} {'builds':>6s} {'avg':>13s} {'wks+':>5s} {'best vs 3rd':>14s} {'wks+':>5s} {'top1%/wk':>9s} {'top0.1%/wk':>10s} {'QB own':>7s} {'QBs':>4s}")
    for arm in [a for a in x.arm.unique() if a != 'live']:
        pairs = x[x.arm == arm][['week', 'seed']].drop_duplicates()
        A = x[x.arm == arm].groupby('week').mean(numeric_only=True); L = L0.merge(pairs).groupby('week').mean(numeric_only=True)
        da, dg = A.avg - L.avg, A.gap3 - L.gap3; n = len(da); se = lambda s: s.std(ddof=1) / math.sqrt(len(s))
        print(f"{arm:16s} {len(pairs):6d} {da.mean():+6.1f} ± {se(da):3.1f} {int((da > 0).sum()):2d}/{n} {dg.mean():+7.1f} ± {se(dg):3.1f} {int((dg > 0).sum()):2d}/{n} {(A.n_top1 - L.n_top1).mean():+9.2f} {(A.n_top01 - L.n_top01).mean():+10.2f} {A.qb_real.mean():6.1f}% {A.qbs.mean():4.1f}")
