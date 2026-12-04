"""This week's tournaments ranked by our chance of a top-3 finish. Uses where our replayed lineups really finished in
the 2026 Play-Action fields (7 weeks x seeds). -> out/board.json"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths
OUT = paths.cache('weekly')
import json, collections, numpy as np
from scipy.stats import binom
R = json.load(open(f'{OUT}/score.json')); C = json.load(open(f'{OUT}/contests.json'))['contests']
rows = [r for r in R['arms']['p90'] if r['sub'] == 'all50' and 'q_order' in r]
def entry_q(r, k):
    """quantiles of the k lineups we would enter: every other from the top (#1,3,5..) as played"""
    order = list(range(0, 50, 2)) + list(range(1, 50, 2))
    return [r['q_order'][i] for i in order[:k]]
def p_top3(n, k, sharp=1.0):
    byw = collections.defaultdict(list)
    for r in rows:
        qb = min(entry_q(r, k)) * sharp
        byw[r['week']].append(float(binom.cdf(2, max(n - k, 0), min(qb, 1.0))))
    w = [np.mean(v) for v in byw.values()]
    return float(np.mean(w)), float(np.std(w, ddof=1) / np.sqrt(len(w)))
# how much better than chance are our lineups at the top (all 50, all week-seeds)
allq = np.array([q for r in rows for q in r['q_order']])
edge = {x: float((allq <= x).mean() / x) for x in (0.10, 0.01, 0.003, 0.001)}
cnt = {x: int((allq <= x).sum()) for x in (0.10, 0.01, 0.003, 0.001)}
print("lineups graded:", len(allq), "| share in the top 10% / 1% / 0.3% / 0.1% relative to chance:", {k: round(v, 2) for k, v in edge.items()}, cnt)
out = []
BUDGET = 100
for c in C:
    if not c['p1'] or (c['p2'] is None and 'Winner' not in c['name']): pass
    k = int(min(c['max_entries'], 20, BUDGET // c['fee']))
    if k < 1: continue
    p, se = p_top3(c['size'], k); ps, _ = p_top3(c['size'], k, sharp=1.5)
    chance = 1 - float(binom.pmf(0, k, 3 / c['size']))
    big = min(1.0, edge[0.001] * chance) if c['size'] >= 20000 else None      # too rare to see in 7 weeks: chance x our measured top-0.1% multiple
    out.append(dict(**c, k=k, cost=round(k * c['fee'], 2), p_top3=p, se=se, p_top3_sharp=ps, chance=chance, p_big=big,
                    avg3=float(np.mean([x for x in (c['p1'], c['p2'], c['p3']) if x is not None])) if c['p1'] else None))
json.dump(dict(edge=edge, counts=cnt, n_lineups=len(allq), weeks=sorted({r['week'] for r in rows}), seeds=sorted({r['seed'] for r in rows}), contests=out), open(f'{OUT}/board.json', 'w'), indent=1)
print(f"{'fee':>5} {'field':>8} {'max':>4} {'k':>3} {'cost':>6} | {'1st':>9} {'2nd':>8} {'3rd':>8} | {'top3/wk':>8} {'±':>5} {'sharper':>8} {'chance':>7} | name")
for o in sorted(out, key=lambda o: -o['p_top3']):
    f = lambda v: f"{v:>8,.0f}" if v is not None else "       -"
    print(f"{o['fee']:>5} {o['size']:>8,} {o['max_entries']:>4} {o['k']:>3} {o['cost']:>6.2f} | {f(o['p1'])} {f(o['p2'])} {f(o['p3'])} | {o['p_top3']:>8.2%} {o['se']:>5.1%} {o['p_top3_sharp']:>8.2%} {o['chance']:>7.2%} | {o['name'][:50]}")
