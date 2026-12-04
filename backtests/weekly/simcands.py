"""Sim-driven candidates against the live candidates (2026-12-04).

The live builder scores every candidate on projection and ceiling plus light noise. Here each candidate's score also
carries one simulated outcome (`build_lineups.py --cand-draw`):
  d30     0.7 live score + 0.3 the players' points in one sim draw
  d50     half and half (how the Thanksgiving lineups were made)
  d100    the best lineup for one sim draw
  d100n5  the best lineup for the average of five draws
Built with `pool2.py <week> <seed> <tag> --cand-draw W [--cand-draw-n N] --cand-draw-from 1600`: the candidates only see
draw columns 1600-1999, so ranking on columns 0-1599 is a clean, held-out ranking. Everything is ranked by k3 and the 50
are taken with the usual exposure cap.
  <tag>      the arm's own 400 candidates, ranked on the 1,600 held-out draws
  mix_<tag>  the live 400 and the arm's 400 ranked together (does adding them to the pool help?)
  <tag>_all  the arm's candidates ranked on all 2,000 draws (slightly flattered: it has seen 400 of them)
Baseline `live`: the live candidates ranked on the same 1,600 draws. `live_all` = the live build as it is (2,000 draws).
-> cache/weekly/simcands.json
"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths
OUT = paths.cache('weekly')
import json, math, pickle, collections
import numpy as np, pandas as pd
from lib import *
import testbed

TAGS = ['d30', 'd50', 'd100', 'd100n5']
HOLD = 1600


def select(cands, key, n=50, cap=18):
    order = np.argsort(-key, kind='mergesort'); c = cap
    while True:
        used, kept = collections.Counter(), []
        for k in order:
            if len(kept) >= n: break
            if all(used[i] < c for i in cands[k]):
                kept.append(int(k)); used.update(cands[k])
        if len(kept) >= n or c > n: return kept
        c += 1


if __name__ == "__main__":
    rows, pool_rows = [], []
    for W in testbed.WEEKS:
        base, pools, P, M, S, draws = load_week(W); has_field = W in BARS
        if has_field: apply_real_points(W, P); b = BARS[W]
        act = lambda c: sum(P[i]['act'] or 0 for i in c)
        k3 = lambda T: T.mean(1) + 3 * T.std(1)
        def grade(arm, seed, cands, key, src=None):
            kept = select(cands, key); p = np.array([act(cands[k]) for k in kept])
            for sub, idx in (("all50", slice(0, 50)), ("top20", slice(0, 20)), ("every_other", testbed.ENTERED)):
                q = p[idx]; r = dict(week=W, seed=seed, arm=arm, sub=sub, avg=float(q.mean()), best=float(q.max()),
                                     own=float(np.mean([sum(P[i]['own'] for i in cands[k]) for k in np.array(kept)[idx]])),
                                     proj=float(np.mean([sum(P[i]['proj'] for i in cands[k]) for k in np.array(kept)[idx]])))
                if has_field: r.update(gap3=float(q.max() - b['third']), n_top1=int((q >= b['top1']).sum()), n_top01=int((q >= b['top01']).sum()))
                if src is not None: r['from_new'] = float(np.mean([src[k] for k in np.array(kept)[idx]]))
                rows.append(r)
        def pool_stat(arm, seed, cands):
            a = np.array([act(c) for c in cands]); r = dict(week=W, seed=seed, arm=arm, n=len(cands), avg=float(a.mean()), best=float(a.max()), players=len({i for c in cands for i in c}))
            if has_field: r.update(gap3=float(a.max() - b['third']), n_top1=int((a >= b['top1']).sum()), n_top01=int((a >= b['top01']).sum()))
            pool_rows.append(r)
        for seed, pl in sorted(pools.items()):
            live = pl['cands']; TL = totals(live, draws, S)
            grade('live_all', seed, live, k3(TL)); grade('live', seed, live, k3(TL[:, :HOLD])); pool_stat('live', seed, live)
            for tag in TAGS:
                try: v = pickle.load(open(f'{OUT}/var_{tag}_{W}_{seed}.pkl', 'rb'))
                except FileNotFoundError: continue
                c = v['cands']; T = totals(c, draws, S)
                assert v.get('cand_draws') is None or int(np.min(v['cand_draws'])) >= HOLD, "candidates saw held-out draws"
                grade(tag, seed, c, k3(T[:, :HOLD])); grade(tag + '_all', seed, c, k3(T)); pool_stat(tag, seed, c)
                seen = {tuple(sorted(x)) for x in live}; extra = [x for x in c if tuple(sorted(x)) not in seen]
                both = live + extra; TB = np.concatenate([TL, totals(extra, draws, S)]) if extra else TL
                grade('mix_' + tag, seed, both, k3(TB[:, :HOLD]), src=[0] * len(live) + [1] * len(extra))
        print(W, 'done', flush=True)
    json.dump(dict(rows=rows, pool=pool_rows), open(f'{OUT}/simcands.json', 'w'))

    d = pd.DataFrame(rows); pr = pd.DataFrame(pool_rows)
    done = d.groupby('arm').apply(lambda x: x[['week', 'seed']].drop_duplicates().shape[0])
    print("\nweek-seeds per arm:", done.to_dict())
    print("\n== candidate pools (per build of 400) ==")
    g = pr.groupby(['arm', 'week']).mean(numeric_only=True).groupby('arm').mean()
    print(g[['players', 'avg', 'best', 'gap3', 'n_top1', 'n_top01']].round(2).to_string())
    for sub in ("every_other", "all50", "top20"):
        x = d[d['sub'] == sub]
        for basearm, arms in (('live', [a for a in x.arm.unique() if a not in ('live', 'live_all') and not a.endswith('_all')]), ('live_all', [a for a in x.arm.unique() if a.endswith('_all') and a != 'live_all'])):
            if not arms: continue
            print(f"\n== {sub}, against {basearm} ==")
            print(f"{'arm':12s} {'avg':>13s} {'wks+':>6s} {'best lineup':>14s} {'wks+':>6s} {'best vs 3rd':>14s} {'top1%/wk':>9s} {'top0.1%/wk':>10s} {'own':>5s} {'proj':>6s} {'new%':>5s}")
            for arm in arms:
                pairs = x[x.arm == arm][['week', 'seed']].drop_duplicates()       # compare on the week-seeds the arm has
                A = x[x.arm == arm].merge(pairs).groupby('week').mean(numeric_only=True); L = x[x.arm == basearm].merge(pairs).groupby('week').mean(numeric_only=True)
                da, db = A.avg - L.avg, A.best - L.best; n = len(da); f = A.dropna(subset=['gap3']).index if 'gap3' in A else []
                dg = (A.gap3 - L.gap3).loc[f] if len(f) else pd.Series(dtype=float)
                se = lambda s: s.std(ddof=1) / math.sqrt(len(s)) if len(s) > 1 else float('nan')
                print(f"{arm:12s} {da.mean():+6.1f} ± {se(da):3.1f} {int((da > 0).sum()):3d}/{n:<2d} {db.mean():+7.1f} ± {se(db):3.1f} {int((db > 0).sum()):3d}/{n:<2d} {dg.mean():+7.1f} ± {se(dg):3.1f}"
                      f" {(A.n_top1 - L.n_top1).loc[f].mean():+9.2f} {(A.n_top01 - L.n_top01).loc[f].mean():+10.2f} {A.own.mean():5.0f} {A.proj.mean():6.1f}" + (f" {100 * A.from_new.mean():4.0f}%" if 'from_new' in A and A.from_new.notna().any() else ""))
