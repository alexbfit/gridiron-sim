import os, sys; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths
WPOOL = paths.cache('watchpool')
import json, glob, collections, numpy as np, sys

D = {}
for f in sorted(glob.glob(f'{WPOOL}/DK-2026-*-main.json')):
    d = json.load(open(f)); D[d['week']] = d
print("weeks:", sorted(D))
print(f"\n{'wk':>3} {'entries':>8} {'3rd':>6} {'top.1%':>6} {'top1%':>6} | {'Sun50 best':>10} {'pool best':>9} {'gap to 3rd':>10} | {'>=top1%':>7} {'>=top.1%':>8} {'>=3rd':>5} | {'beat Sun50 best':>15} | best lineup: pool rank, shape, would-have-finished")
shape = collections.defaultdict(lambda: collections.Counter()); band = collections.defaultdict(lambda: collections.Counter()); arm = collections.defaultdict(lambda: collections.Counter())
rows = []
for w, d in sorted(D.items()):
    g = d['graded']; f = g.get('field'); a = g['all']; s = g.get('sunday_50') or {}
    t = g['top'][0]
    if f:
        print(f"{w:>3} {f['entries']:>8,} {f['third']:>6.1f} {f['top01']:>6.1f} {f['top1']:>6.1f} | {s.get('best', float('nan')):>10.1f} {a['best']:>9.1f} {a['best'] - f['third']:>+10.1f} | {a['top1']:>7} {a['top01']:>8} {a['top3']:>5} | {s.get('pool_lineups_above_best', 0):>15} | #{t['rank_in_pool']}, {t['shape']}, {t['field_rank']:,}")
        for L in d['lineups']:
            import watch_pool as wp
            k = wp.shape_label(L['stack'], L['back'])
            for key, tab in ((k, shape), (L['arm'], arm), (('#1-50' if L['rank'] <= 50 else '#51-150' if L['rank'] <= 150 else '#151-300' if L['rank'] <= 300 else '#301-600' if L['rank'] <= 600 else '#601-1000'), band)):
                tab[key]['n'] += 1; tab[key]['pts'] += L['pts']; tab[key]['top10'] += L['pts'] >= f['top10']; tab[key]['top1'] += L['pts'] >= f['top1']; tab[key]['top01'] += L['pts'] >= f['top01']; tab[key]['top3'] += L['pts'] >= f['third']
                tab[key]['pct'] += 1 - L['field_rank'] / f['entries']
        rows.append((w, a['best'] - f['third'], s.get('best', np.nan) - f['third']))
    else:
        print(f"{w:>3} {'no field':>8} {'':>6} {'':>6} {'':>6} | {s.get('best', float('nan')):>10.1f} {a['best']:>9.1f} {'':>10} | {'':>7} {'':>8} {'':>5} | {s.get('pool_lineups_above_best', 0):>15} | #{t['rank_in_pool']}, {t['shape']}")
print("\navg gap to 3rd: pool best", round(float(np.mean([r[1] for r in rows])), 1), "| Sunday 50 best", round(float(np.nanmean([r[2] for r in rows])), 1), "| weeks", len(rows))
for name, tab in (("by shape (weeks with a field)", shape), ("by arm", arm), ("by rank in the pool", band)):
    print(f"\n{name}: {'':<26} {'n':>5} {'avg pts':>7} {'beats field':>11} {'top10%':>7} {'top1%':>6} {'top.1%':>6} {'>=3rd':>5} | top-1% rate vs chance")
    for k, c in sorted(tab.items(), key=lambda kv: -kv[1]['n']):
        print(f"  {k:<32} {c['n']:>5} {c['pts']/c['n']:>7.1f} {c['pct']/c['n']:>10.1%} {c['top10']/c['n']:>7.1%} {c['top1']:>6} {c['top01']:>6} {c['top3']:>5} | {c['top1']/c['n']/0.01:>4.1f}x")
