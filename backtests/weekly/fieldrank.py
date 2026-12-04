"""Field-relative ranking against k3, on the saved candidates (2026-12-04).

Same 400 candidates per week and seed; only the ranking key changes. Keys are built from "cut lines per sim draw":
where the top 1%, top 0.1% and 3rd place of a field would have been in each of the 2,000 draws.
  real_*   lines from every real entry of that week's contest (fieldbars.py). Not knowable before lock: this is the
           ceiling for any field model.
  proj_*   lines from a field sampled from our projected ownership (the model the builder has today)
  rown_*   same sampler fed the real ownership (perfect ownership, modelled structure)
  fit_*    the sampler's field re-weighted to look like real fields, weights learned on the OTHER weeks (fieldfit.py)
Key shapes: top1 / top01 = share of draws at or above the line; rel3 = mean + 3 sd of (lineup - top-0.1% line);
soft = smooth chance of clearing the top-0.1% line; mix = average of the k3 rank and the top01 rank.
-> cache/weekly/fieldrank.json
"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths
OUT = paths.cache('weekly')
import json, math, collections
import numpy as np
from scipy.stats import norm, rankdata
from lib import *
import testbed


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


def keys_from(T, k3, lines, tag):
    """lines: dict(bar1, bar01, bar3) each (S,). Ties are broken by k3 so an all-zero key falls back to the live order."""
    eps = 1e-9 * k3
    top1 = (T >= lines['bar1']).mean(1); top01 = (T >= lines['bar01']).mean(1)
    Dm = T - lines['bar01']
    out = {f'{tag}_top1': top1 + eps, f'{tag}_top01': top01 + 1e-4 * top1 + eps, f'{tag}_rel3': Dm.mean(1) + 3 * Dm.std(1),
           f'{tag}_soft': norm.cdf(Dm / 6.0).mean(1), f'{tag}_mix': -(rankdata(-k3) + rankdata(-(top01 + 1e-4 * top1 + eps)))}
    if 'bar3' in lines: out[f'{tag}_top3'] = (T >= lines['bar3']).mean(1) + 1e-2 * top01 + 1e-6 * top1 + eps
    return out


def load_lines(W, S):
    L = {}
    z = np.load(f'{OUT}/fieldbars_{W}.npz'); L['real'] = dict(bar1=z['bar1'], bar01=z['bar01'], bar3=z['bar3'])
    try:
        m = np.load(f'{OUT}/fieldfit_{W}.npz')
        for tag in ('proj', 'rown', 'fit', 'fitr'):
            if f'{tag}_bar1' in m: L[tag] = dict(bar1=m[f'{tag}_bar1'], bar01=m[f'{tag}_bar01'])
    except FileNotFoundError: pass
    return L


if __name__ == "__main__":
    rows, info = [], {}
    for W in FIELD_WEEKS:
        base, pools, P, M, S, draws = load_week(W); apply_real_points(W, P); b = BARS[W]
        act = lambda c: sum(P[i]['act'] or 0 for i in c)
        lines = load_lines(W, S)
        info[W] = {t: dict(top1=float(v['bar1'].mean()), top01=float(v['bar01'].mean()), r01=float(np.corrcoef(v['bar01'], lines['real']['bar01'])[0, 1]),
                           q_real01=float((lines[t]['bar01'] < b['top01']).mean())) for t, v in lines.items()}
        for seed, pl in sorted(pools.items()):
            cands = pl['cands']; T = totals(cands, draws, S); k3 = T.mean(1) + 3 * T.std(1); a = np.array([act(c) for c in cands])
            K = dict(live=k3, p90=np.percentile(T, 90, axis=1))
            for tag, ln in lines.items(): K.update(keys_from(T, k3, ln, tag))
            base_kept = None
            for arm, key in K.items():
                kept = select(cands, key); p = a[kept]
                if arm == 'live': base_kept = set(kept)
                for sub, idx in (("all50", slice(0, 50)), ("top20", slice(0, 20)), ("every_other", testbed.ENTERED)):
                    q = p[idx]
                    rows.append(dict(week=W, seed=seed, arm=arm, sub=sub, avg=float(q.mean()), best=float(q.max()), gap3=float(q.max() - b['third']),
                                     n_top1=int((q >= b['top1']).sum()), n_top01=int((q >= b['top01']).sum()), shared=len(base_kept & set(kept)) if sub == 'all50' else None,
                                     own=float(np.mean([sum(P[i]['own'] for i in cands[k]) for k in np.array(kept)[idx]]))))
        print(W, info[W], flush=True)
    json.dump(dict(rows=rows, info=info), open(f'{OUT}/fieldrank.json', 'w'))

    # report: differences from live, seeds averaged inside a week, standard error across weeks
    import pandas as pd
    d = pd.DataFrame(rows); arms = [x for x in d.arm.unique() if x != 'live']
    for sub in ("every_other", "all50", "top20"):
        g = d[d['sub'] == sub].groupby(['arm', 'week'])[['avg', 'gap3', 'n_top1', 'n_top01', 'own']].mean()
        L = g.loc['live']; print(f"\n== {sub} ==  live: avg {L.avg.mean():.1f}  best vs 3rd {L.gap3.mean():+.1f}  top1%/wk {L.n_top1.mean():.2f}  top0.1%/wk {L.n_top01.mean():.2f}  own {L.own.mean():.0f}")
        print(f"{'arm':12s} {'avg':>13s} {'wks+':>5s} {'best vs 3rd':>14s} {'wks+':>5s} {'top1%/wk':>9s} {'top0.1%/wk':>10s} {'own':>5s}")
        for arm in arms:
            x = g.loc[arm]; da, dg = x.avg - L.avg, x.gap3 - L.gap3; n = len(da)
            print(f"{arm:12s} {da.mean():+6.1f} ± {da.std(ddof=1) / math.sqrt(n):3.1f} {int((da > 0).sum()):3d}/{n} {dg.mean():+7.1f} ± {dg.std(ddof=1) / math.sqrt(n):3.1f} {int((dg > 0).sum()):3d}/{n}"
                  f" {x.n_top1.mean() - L.n_top1.mean():+9.2f} {x.n_top01.mean() - L.n_top01.mean():+10.2f} {x.own.mean():5.0f}")
