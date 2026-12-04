"""Do the board's flags line up with points beyond the projection? 2026 weeks 4-12, the projection the build used."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths
OUT = paths.cache('lateswap')
import sys, json, collections, numpy as np

import matchups as mu
data = mu.load_nflverse(2026)
rows = []
for W in range(4, 13):
    d = json.load(open(f'{OUT}/players_{W}.json'))
    b = mu.build_board(data, 2026, W, d['games'], None)
    side = {s['off']: s for g in b['games'] for s in g['sides'] if s.get('rated')}
    spot = {(s['off'], s['kind']): s for s in b['spots']}
    for p in d['players']:
        if p['pos'] not in ('QB', 'RB', 'WR', 'TE') or p['proj'] is None or p['proj'] < 8 or p['actual'] is None or p['team'] not in side: continue
        if p['actual'] == 0 or p['status'] in ('O', 'D', 'IR', 'OUT'): continue            # did not play
        s = side[p['team']]; kind = 'run' if p['pos'] == 'RB' else 'pass'
        rows.append(dict(w=W, pos=p['pos'], name=p['name'], resid=p['actual'] - p['proj'], own=p['own'], proj=p['proj'],
                         spot=spot[(p['team'], kind)]['score'], te_spot=spot[(p['team'], 'te')]['score'],
                         edge=s[kind]['edge'], off=s[kind]['off'], de=s[kind]['def'], dvp=s['position'][p['pos']]['z'], pocket=s['pocket']['edge'],
                         sec=s['n_out']['secondary'], front=s['n_out']['front'], ol=s['n_out']['oline']))
print(len(rows), 'player-weeks, weeks', sorted({r['w'] for r in rows}), '| mean resid', round(np.mean([r['resid'] for r in rows]), 2))
def wk_stat(sel_hi, sel_lo, label):
    """mean residual of the flagged group minus the rest, week by week (weeks are the independent unit)."""
    ds, nh = [], 0
    for W in sorted({r['w'] for r in rows}):
        hi = [r['resid'] for r in rows if r['w'] == W and sel_hi(r)]; lo = [r['resid'] for r in rows if r['w'] == W and sel_lo(r)]
        if len(hi) >= 2 and len(lo) >= 2: ds.append(np.mean(hi) - np.mean(lo)); nh += len(hi)
    hi_all = [r for r in rows if sel_hi(r)]
    if not ds: print(f"  {label:58} n/a"); return
    print(f"  {label:58} flagged n {len(hi_all):4d}  resid {np.mean([r['resid'] for r in hi_all]):+5.2f}  vs rest {np.mean(ds):+5.2f} ±{np.std(ds)/len(ds)**.5:.2f}  weeks+ {sum(x>0 for x in ds)}/{len(ds)}  own {np.mean([r['own'] for r in hi_all]):4.1f}%")
for pos in (('QB', 'WR', 'TE'), ('RB',), ('WR',), ('TE',), ('QB',)):
    R = [r for r in rows if r['pos'] in pos]; print(f"-- {'/'.join(pos)}: {len(R)} player-weeks; corr(spot score, resid) {np.corrcoef([r['spot'] for r in R], [r['resid'] for r in R])[0,1]:+.3f}; corr(spot, own) {np.corrcoef([r['spot'] for r in R], [r['own'] for r in R])[0,1]:+.3f}")
    inpos = lambda r: r['pos'] in pos
    q = np.percentile([r['spot'] for r in R], [25, 75])
    wk_stat(lambda r: inpos(r) and r['spot'] >= q[1], lambda r: inpos(r) and r['spot'] < q[1], "spot score, top quarter")
    wk_stat(lambda r: inpos(r) and r['spot'] <= q[0], lambda r: inpos(r) and r['spot'] > q[0], "spot score, bottom quarter")
    wk_stat(lambda r: inpos(r) and r['de'] >= 0.8, lambda r: inpos(r) and r['de'] < 0.8, "weak defense unit (z >= 0.8)")
    wk_stat(lambda r: inpos(r) and r['dvp'] >= 0.8, lambda r: inpos(r) and r['dvp'] < 0.8, "defense soft vs this position (z >= 0.8)")
    if pos != ('RB',):
        wk_stat(lambda r: inpos(r) and r['sec'] >= 1, lambda r: inpos(r) and r['sec'] == 0, "defense missing 1+ secondary regular")
        wk_stat(lambda r: inpos(r) and r['sec'] >= 2, lambda r: inpos(r) and r['sec'] < 2, "defense missing 2+ secondary regulars")
        wk_stat(lambda r: inpos(r) and r['pocket'] <= -0.8, lambda r: inpos(r) and r['pocket'] > -0.8, "bad pocket matchup (z <= -0.8)")
    else:
        wk_stat(lambda r: inpos(r) and r['front'] >= 1, lambda r: inpos(r) and r['front'] == 0, "defense missing 1+ front-seven regular")
        wk_stat(lambda r: inpos(r) and r['front'] >= 2, lambda r: inpos(r) and r['front'] < 2, "defense missing 2+ front-seven regulars")
        wk_stat(lambda r: inpos(r) and r['ol'] >= 1, lambda r: inpos(r) and r['ol'] == 0, "own line missing 1+ regular")
json.dump(rows, open(f'{OUT}/mcheck_rows.json', 'w'))
