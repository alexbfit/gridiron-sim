"""Dollars: each arm's 20 lineups entered in the $3 Play-Action and the $4 Front Four (same 20 in both), against each week's real field.
The contest is held at today's size (198,176 / 8,917): a lineup with A real entries above it finishes behind Binomial(A, size/N) of them."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths
OUT = paths.cache('weekly')
import pickle, glob, json, collections
import numpy as np
from scipy.stats import binom
from lib import *
PAY = json.load(open(f'{OUT}/payouts.json')); SIZE = {"play_action": 198176, "front_four": 8917}; FEE = {"play_action": 3, "front_four": 4}
def prize(above, N, contest):
    p = min(1.0, (SIZE[contest] - 1) / N); out = np.zeros(len(above))
    for a, b, v in PAY[contest]:
        out += v * (binom.cdf(b - 1, above, p) - (binom.cdf(a - 2, above, p) if a >= 2 else 0))
    return out
def p90(ids, draws): return float(np.percentile(sum(draws(i) for i in ids), 90))
rows = []
for W in FIELD_WEEKS:
    base, pools, P, M, S, draws = load_week(W); apply_real_points(W, P)
    f = pickle.load(open(f'{OUT}/field_{W}.pkl', 'rb')); N = len(f)
    act = lambda c: sum(P[i]['act'] or 0 for i in c)
    for path in sorted(glob.glob(f'{OUT}/core_{W}_*.pkl')):
        d = pickle.load(open(path, 'rb')); seed = d['seed']
        arms = {"live_eo20": d['live50'][0:40:2], "live_top20": d['live50'][:20], **d['arms']}
        kept = pools[seed].get('kept')
        if kept: 
            K = [[str(i) for i in (x['ids'] if isinstance(x, dict) else x)] for x in kept]
            arms["p90_eo20"] = K[0:40:2]; arms["p90_top20"] = K[:20]
        for arm, L in arms.items():
            if not L: continue
            pts = np.array([act(c) for c in L]); above = N - np.searchsorted(f, pts, side='right')
            r = dict(week=W, seed=seed, arm=arm, n=len(L), best=float(pts.max()), best_rank=int(above.min() + 1))
            for c in SIZE:
                w = prize(above, N, c); r[c] = float(w.sum()); r[c + "_cashed"] = int((w >= FEE[c]).sum()); r[c + "_top"] = float(w.max())
            r["won"] = r["play_action"] + r["front_four"]; r["cost"] = len(L) * 7; r["net"] = r["won"] - r["cost"]
            rows.append(r)
json.dump(rows, open(f'{OUT}/money.json', 'w'))
ARMS = ["live_eo20", "live_top20", "p90_eo20", "p90_top20", "model3", "model4", "stack3", "stack4", "chalk3", "value3", "hindsight3"]
def byweek(arm, f, seeds=None):
    d = collections.defaultdict(list)
    for r in rows:
        if r['arm'] == arm and (seeds is None or r['seed'] in seeds): d[r['week']].append(r[f])
    return {w: float(np.mean(v)) for w, v in d.items()}
print(f"{'arm':12} {'ws':>3} {'cost':>6} {'PA won':>8} {'FF won':>8} {'    net':>9} {'ROI':>6}  {'median wk net':>8} {'wks +':>5}  per week net (seeds averaged)")
for arm in ARMS:
    n = byweek(arm, 'net'); 
    if not n: continue
    pa, ff, cost = byweek(arm, 'play_action'), byweek(arm, 'front_four'), byweek(arm, 'cost')
    ws = sum(1 for r in rows if r['arm'] == arm)
    print(f"{arm:12} {ws:>3} {sum(cost.values()):6.0f} {sum(pa.values()):8.0f} {sum(ff.values()):8.0f} {sum(n.values()):+9.0f} {sum(n.values())/sum(cost.values()):+6.0%}  {np.median(list(n.values())):+8.0f} {sum(v>0 for v in n.values()):>3}/{len(n)}  " + " ".join(f"{w}:{n[w]:+.0f}" for w in sorted(n)))
print("\nper seed, net over the field weeks:")
for arm in ARMS:
    out = []
    for s in (7, 11, 13):
        v = [r['net'] for r in rows if r['arm'] == arm and r['seed'] == s]
        if v: out.append(f"seed {s}: {sum(v):+7.0f} ({len(v)} wks)")
    print(f"{arm:12} " + " | ".join(out))
print("\nweek-seed detail, net and biggest single prize (PA / FF):")
for arm in ("live_eo20", "model3", "stack3", "stack4"):
    print(arm)
    for r in sorted((r for r in rows if r['arm'] == arm), key=lambda r: (r['week'], r['seed'])):
        print(f"   wk{r['week']:>2} s{r['seed']:>2} net {r['net']:+8.0f}  PA {r['play_action']:8.0f} (top {r['play_action_top']:7.0f}, cashed {r['play_action_cashed']:>2})  FF {r['front_four']:7.0f} (top {r['front_four_top']:6.0f}, cashed {r['front_four_cashed']:>2})  best {r['best']:.1f} rank {r['best_rank']}")
