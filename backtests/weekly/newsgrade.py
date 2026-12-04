"""Grade the news-reader replay (2026-12-04): seed 7, each Sunday rebuilt three ways on the same board:
  none   no news adjustments (the plain replay)        ncut   cuts, sets that lower, and excludes only
  nall   every adjustment at the applied bar (boosts too)     played   the 50 actually saved that Sunday (for reference)
-> cache/weekly/newsgrade.json"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths
OUT = paths.cache('weekly')
import json, pickle, collections
import numpy as np
from lib import *
import testbed
def select(cands, key, n=50, cap=18):
    order = np.argsort(-key, kind='mergesort'); c = cap
    while True:
        used, kept = collections.Counter(), []
        for k in order:
            if len(kept) >= n: break
            if all(used[i] < c for i in cands[k]): kept.append(int(k)); used.update(cands[k])
        if len(kept) >= n or c > 50: return kept
        c += 1
TIM = {(r['week'], r['sub']): r for r in json.load(open(f'{OUT}/timing.json'))['rows'] if r['set'] == 'played'}
rows = []
for W in testbed.WEEKS:
    base, pools, P, M, S, draws = load_week(W); has_field = W in BARS
    if has_field: apply_real_points(W, P); b = BARS[W]
    act = lambda c: sum((P[i]['act'] or 0) if i in P else 0 for i in c)
    arms = {"none": pools[7]}
    for a in ("nall", "ncut"):
        try: arms[a] = pickle.load(open(f'{OUT}/var_{a}_{W}_7.pkl', 'rb'))
        except FileNotFoundError: pass
    boosted = set()
    try: boosted = {l.split(' ->')[0].rsplit(' ', 1)[0] for l in open(f'{OUT}/news_flags_nall_{W}.txt') if '->' in l and float(l.split('-> ')[1].split(' ')[0]) > float(l.split(' ->')[0].rsplit(' ', 1)[1])}
    except FileNotFoundError: pass
    for a, pl in arms.items():
        for rank, L in (("p90", pl['kept']), ("k3", None)):
            if L is None:      # k3 on the plain replay draws: the news arms' own scaled draws were not saved, so their k3 is not available
                if a != "none": continue
                T = totals(pl['cands'], draws, S); L = [pl['cands'][k] for k in select(pl['cands'], T.mean(1) + 3 * T.std(1))]
            pts = np.array([act(c) for c in L])
            for sub, idx in (("all50", slice(0, 50)), ("top20", slice(0, 20)), ("every_other", slice(0, 40, 2))):
                p = pts[idx]; r = dict(week=W, arm=a, rank=rank, sub=sub, avg=float(p.mean()), best=float(p.max()), boosted=float(np.mean([sum(1 for i in c if P.get(i, {}).get('name') in boosted) for c in L[idx]])))
                if has_field: r.update(gap3=float(p.max() - b['third']), n_top1=int((p >= b['top1']).sum()), n_top10=int((p >= b['top10']).sum()))
                rows.append(r)
    for sub in ("all50", "top20", "every_other"):
        t = TIM[(W, sub)]; rows.append(dict(week=W, arm="played", rank="p90", sub=sub, **{k: t[k] for k in ('avg', 'best', 'gap3', 'n_top1', 'n_top10') if k in t}))
json.dump(rows, open(f'{OUT}/newsgrade.json', 'w'))
def wk(arm, rank, sub, f): return {r['week']: r[f] for r in rows if r['arm'] == arm and r['rank'] == rank and r['sub'] == sub and f in r}
for sub in ("all50", "top20", "every_other"):
    print(f"\n== {sub} (p90 ranking, as live then): average points by week")
    print("week     " + " ".join(f"{w:>6}" for w in testbed.WEEKS) + "    mean  boosted players per lineup")
    for a in ("played", "nall", "ncut", "none"):
        d = wk(a, "p90", sub, "avg"); bo = wk(a, "p90", sub, "boosted")
        print(f"{a:8} " + " ".join(f"{d.get(w, float('nan')):6.1f}" for w in testbed.WEEKS) + f"  {np.mean(list(d.values())):6.1f}  {np.mean(list(bo.values())) if bo else float('nan'):.2f}")
    for a, ref in (("nall", "none"), ("ncut", "none"), ("ncut", "nall"), ("nall", "played"), ("none", "played")):
        out = f"   {a:5} minus {ref:6}:"
        for f, nm in (("avg", "avg"), ("best", "best"), ("gap3", "vs 3rd"), ("n_top1", "top-1%"), ("n_top10", "top-10%")):
            x, y = wk(a, "p90", sub, f), wk(ref, "p90", sub, f); ws = sorted(set(x) & set(y))
            if len(ws) < 3: continue
            dd = np.array([x[w] - y[w] for w in ws]); out += f"  {nm} {dd.mean():+6.2f} ± {dd.std(ddof=1) / len(dd) ** .5:4.2f} ({(dd > 1e-9).sum()}/{len(dd)})"
        print(out)
