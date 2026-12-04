import os, sys; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths
OUT = paths.cache('weekly')
import sys, pickle, glob, json, collections, itertools
import numpy as np
from scipy.stats import poisson
from lib import *
ARMS = ["live_eo20", "live_top20", "model3", "model4", "stack3", "stack4", "chalk3", "value3", "hindsight3"]
NICE = {"live_eo20": "Live: every other of the 50", "live_top20": "Top 20 by rank (no lock)", "model3": "Lock the build's 3 favourites", "model4": "Lock the build's 4 favourites",
        "stack3": "Lock the #1 lineup's QB + 2 catchers", "stack4": "…plus its bring-back", "chalk3": "Lock the 3 most popular (projected)", "value3": "Lock the 3 best values (pts per $)",
        "hindsight3": "Hindsight: lock the 3 biggest booms"}
rows, cores = [], []
for W in WEEKS:
    try: base, pools, P, M, S, draws = load_week(W)
    except FileNotFoundError: continue
    has = W in BARS
    if has:
        apply_real_points(W, P); f = pickle.load(open(f'{OUT}/field_{W}.pkl', 'rb')); N = len(f); b = BARS[W]
    act = lambda c: sum(P[i]['act'] or 0 for i in c)
    for path in sorted(glob.glob(f'{OUT}/core_{W}_*.pkl')):
        d = pickle.load(open(path, 'rb')); seed = d['seed']
        arms = {"live_eo20": d['live50'][0:40:2], "live_top20": d['live50'][:20], **d['arms']}
        for arm, L in arms.items():
            if not L: continue
            p = np.array([act(c) for c in L]); T = totals(L, draws, S)
            r = dict(week=W, seed=seed, arm=arm, n=len(L), avg=float(p.mean()), best=float(p.max()), worst=float(p.min()), proj=float(np.mean([sum(P[i]['proj'] for i in c) for c in L])),
                     uniq=len({i for c in L for i in c}), overlap=float(np.mean([len(set(a) & set(c)) for a, c in itertools.combinations(L, 2)])), sim_sd=float(T.std(1).mean()),
                     port_sd=float(T.max(0).std()), port_p99=float(np.percentile(T.max(0), 99)), port_mean_best=float(T.max(0).mean()))
            if has:
                rank = N - np.searchsorted(f, p, side='right') + 1
                r.update(n_top10=int((p >= b['top10']).sum()), n_top1=int((p >= b['top1']).sum()), n_top01=int((p >= b['top01']).sum()), n_top3=int((p > b['third']).sum()),
                         gap3=float(p.max() - b['third']), best_rank=int(rank.min()), q_best=float(rank.min() / N), any1=int((p >= b['top1']).any()), any10=int((p >= b['top10']).any()),
                         beat=float(np.mean(1 - rank / N)))
            rows.append(r)
        for arm, core in d['cores'].items():
            cores.append(dict(week=W, seed=seed, arm=arm, core=[P[i]['name'].strip() for i in core], proj=float(sum(P[i]['proj'] for i in core)), act=float(sum(P[i]['act'] or 0 for i in core)),
                              sal=int(sum(P[i]['salary'] for i in core)), own=float(sum(P[i]['own'] for i in core))))
json.dump(dict(rows=rows, cores=cores), open(f'{OUT}/corescore.json', 'w'))
def wk(arm, f, seeds=None):
    d = collections.defaultdict(list)
    for r in rows:
        if r['arm'] == arm and f in r and (seeds is None or r['seed'] in seeds): d[r['week']].append(r[f])
    return {w: float(np.mean(v)) for w, v in d.items()}
def paired(arm, f):
    a = {(r['week'], r['seed']): r[f] for r in rows if r['arm'] == arm and f in r}; b = {(r['week'], r['seed']): r[f] for r in rows if r['arm'] == 'live_eo20' and f in r}
    byw = collections.defaultdict(list)
    for k in set(a) & set(b): byw[k[0]].append(a[k] - b[k])
    d = np.array([np.mean(v) for v in byw.values()])
    if len(d) < 2: return (float('nan'),) * 2 + (0, 0)
    return float(d.mean()), float(d.std(ddof=1) / np.sqrt(len(d))), int((d > 0).sum()), len(d)
seeds = sorted({r['seed'] for r in rows}); print("week-seeds:", sorted({(r['week'], r['seed']) for r in rows if r['arm'] == 'model3'}).__len__(), "seeds", seeds)
print(f"\n{'arm':38} {'avg':>6} {'Δavg':>12} {'best':>6} {'Δbest':>12} {'top1%/wk':>8} {'Δ':>12} {'top.1%':>6} {'top3':>4} {'gap3':>6} {'Δgap3':>13} {'wks any top1%':>13} {'proj':>6} {'uniq':>4} {'ovl':>4}")
for arm in ARMS:
    if not any(r['arm'] == arm for r in rows): continue
    line = f"{NICE[arm]:38}"
    for f, wd in (("avg", 6), ("best", 6), ("n_top1", 8)):
        lv = wk(arm, f); m, s, pos, n = paired(arm, f); line += f" {np.mean(list(lv.values())):{wd}.2f} {m:+6.2f}±{s:4.2f} "
    t01 = sum(r.get('n_top01', 0) for r in rows if r['arm'] == arm); t3 = sum(r.get('n_top3', 0) for r in rows if r['arm'] == arm)
    g = wk(arm, 'gap3'); m, s, pos, n = paired(arm, 'gap3'); a1 = wk(arm, 'any1')
    line += f" {t01:>6} {t3:>4} {np.mean(list(g.values())):6.1f} {m:+6.1f}±{s:4.1f} {pos}/{n} {np.mean(list(a1.values())):>8.0%}      {np.mean(list(wk(arm, 'proj').values())):6.1f} {np.mean(list(wk(arm, 'uniq').values())):4.0f} {np.mean(list(wk(arm, 'overlap').values())):4.1f}"
    print(line)
print("\nby week, average points of the 20 (seeds averaged):")
print(f"{'arm':38} " + " ".join(f"{w:>6}" for w in WEEKS) + "   sd across weeks")
for arm in ARMS:
    a = wk(arm, 'avg')
    if a: print(f"{NICE[arm]:38} " + " ".join(f"{a.get(w, float('nan')):6.1f}" for w in WEEKS) + f"   {np.std(list(a.values()), ddof=1):5.1f}")
print("\nby week, best lineup minus 3rd place (field weeks):")
for arm in ARMS:
    a = wk(arm, 'gap3')
    if a: print(f"{NICE[arm]:38} " + " ".join(f"{a.get(w, float('nan')):6.1f}" for w in WEEKS))
print("\ntop-1% lineups per week (of 20):")
for arm in ARMS:
    a = wk(arm, 'n_top1')
    if a: print(f"{NICE[arm]:38} " + " ".join(f"{a.get(w, float('nan')):6.1f}" for w in WEEKS))
print("\ncores: projected vs real points of the locked players (seed 7)")
for c in cores:
    if c['seed'] == 7 and c['arm'] in ('model3', 'model4', 'stack3', 'chalk3', 'value3', 'hindsight3'): print(f"  wk{c['week']:>2} {c['arm']:11} proj {c['proj']:5.1f} real {c['act']:5.1f} ({c['act'] - c['proj']:+5.1f})  ${c['sal']:,}  {', '.join(c['core'])}")
print("\ntop-3 chance per week by field size (from the best of the 20's real finish; field as strong as the Play-Action):")
for arm in ARMS:
    rs = [r for r in rows if r['arm'] == arm and 'q_best' in r]
    if not rs: continue
    out = []
    for n in (198176, 8917, 1981):
        byw = collections.defaultdict(list)
        for r in rs: byw[r['week']].append(poisson.cdf(2, r['q_best'] * n))
        out.append(np.mean([np.mean(v) for v in byw.values()]))
    print(f"  {NICE[arm]:38} Play-Action {out[0]:.3%} | Front Four (8,917) {out[1]:.2%} | 2,000-entry {out[2]:.1%}")
