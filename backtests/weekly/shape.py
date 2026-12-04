"""Shape of the real top finishers vs the rest of the field (2026 Play-Action weeks), in our own numbers. -> out/shape.json"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths
OUT = paths.cache('weekly')
import sys, json, collections
import numpy as np
from lib import *
G = collections.defaultdict(list)
for W in FIELD_WEEKS:
    try: base, pools, P, M, S, draws = load_week(W)
    except FileNotFoundError: continue
    real_own, _ = apply_real_points(W, P); N = BARS[W]['entries']; ntop = int(N * .01)
    F = field_lineups(W, P, n=4000, seed=7, top=ntop)
    T = totals([f[0] for f in F], draws, S); mean, sd = T.mean(1), T.std(1)
    kept = pools[7]['kept']; KT = totals(kept, draws, S)
    for k, (ids, pts, rk) in enumerate(F):
        r = rules(ids, P); qb = next(P[i] for i in ids if P[i]['pos'] == 'QB')
        row = dict(week=W, pts=pts, rank=rk, stack=r['stack'], back=r['back'], ok=r['ok'], qb_game=sum(1 for i in ids if P[i]['game'] == qb['game']), max_game=r['max_game'],
                   salary=r['salary'], proj=sum(P[i]['proj'] for i in ids), sim_mean=float(mean[k]), sim_sd=float(sd[k]), own=sum(real_own.get(i, 0) for i in ids),
                   n_le5=sum(1 for i in ids if real_own.get(i, 0) <= 5), te2=r['te'] > 1, qb_rb=r['qb_rb'] > 0, dst_vs=r['dst_vs'] > 0)
        grp = ['top3'] if rk <= 3 else []
        if rk <= 20: grp.append('top20')
        if rk <= int(N * .001): grp.append('top0.1%')
        if rk <= ntop: grp.append('top1%')
        else: grp.append('field')
        for g in grp: G[g].append(row)
    for ids, t in zip(kept, KT):
        r = rules(ids, P); qb = next(P[i] for i in ids if P[i]['pos'] == 'QB')
        G['ours'].append(dict(week=W, pts=sum(P[i]['act'] or 0 for i in ids), rank=0, stack=r['stack'], back=r['back'], ok=r['ok'], qb_game=sum(1 for i in ids if P[i]['game'] == qb['game']),
                              max_game=r['max_game'], salary=r['salary'], proj=sum(P[i]['proj'] for i in ids), sim_mean=float(t.mean()), sim_sd=float(t.std()),
                              own=sum(real_own.get(i, 0) for i in ids), n_le5=sum(1 for i in ids if real_own.get(i, 0) <= 5), te2=False, qb_rb=False, dst_vs=False))
    print(W, {g: sum(1 for x in v if x['week'] == W) for g, v in G.items()}, flush=True)
out = {}
print(f"\n{'group':9} {'n':>6} {'pts':>6} {'proj':>6} {'simsd':>6} {'own':>5} {'<=5%':>5} {'sal':>6} | stack0 1 2 3+ | back0 1 2+ | qbgame>=4 >=5 | rules ok | 2TE qbrb dstvs")
for g in ('top3', 'top20', 'top0.1%', 'top1%', 'field', 'ours'):
    v = G[g]; a = lambda k: float(np.mean([x[k] for x in v])); sh = lambda f: float(np.mean([f(x) for x in v]))
    out[g] = dict(n=len(v), pts=a('pts'), proj=a('proj'), sim_sd=a('sim_sd'), own=a('own'), n_le5=a('n_le5'), salary=a('salary'), stack=[sh(lambda x, s=s: x['stack'] == s) for s in (0, 1, 2)] + [sh(lambda x: x['stack'] >= 3)],
                  back=[sh(lambda x, s=s: x['back'] == s) for s in (0, 1)] + [sh(lambda x: x['back'] >= 2)], qb_game4=sh(lambda x: x['qb_game'] >= 4), qb_game5=sh(lambda x: x['qb_game'] >= 5),
                  ok=a('ok'), te2=a('te2'), qb_rb=a('qb_rb'), dst_vs=a('dst_vs'), max_game=a('max_game'))
    o = out[g]
    print(f"{g:9} {o['n']:6d} {o['pts']:6.1f} {o['proj']:6.1f} {o['sim_sd']:6.1f} {o['own']:5.0f} {o['n_le5']:5.2f} {o['salary']:6.0f} | " + " ".join(f"{x:4.0%}" for x in o['stack']) + " | " + " ".join(f"{x:4.0%}" for x in o['back']) +
          f" | {o['qb_game4']:4.0%} {o['qb_game5']:4.0%} | {o['ok']:4.0%} | {o['te2']:4.0%} {o['qb_rb']:4.0%} {o['dst_vs']:4.0%}")
json.dump(dict(groups=out, rows={g: v for g, v in G.items() if g in ('top3', 'top20')}), open(f'{OUT}/shape.json', 'w'), default=float)
