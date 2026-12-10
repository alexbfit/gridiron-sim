"""Round 105 (Q88): WR/TE projections shrunk toward the week's salary curve. Per-week fit proj ~ salary by position (proj >= 3);
new mean = (1-a) proj + a curve, draws scaled by new/old. Re-rank each pool's live candidates by k3 (mean + 3 sd) with the 35% cap
(timing.select), a = 0 / .5 / 1, positions WR+TE (and 'all' at .5 as a control). Weeks 3-13, seeds 7/11/13. Tune 3-8, hold 9-13."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "harness"))
import pickle, glob, collections, json
import numpy as np
OUT = paths.cache('weekly'); BARS = {int(k): v for k, v in json.load(open(f'{OUT}/bars.json')).items()}
def select(cands, key, n=50, cap=18):
    order = np.argsort(-key, kind='mergesort'); c = cap
    while True:
        used, kept = collections.Counter(), []
        for k in order:
            if len(kept) >= n: break
            if all(used[i] < c for i in cands[k]): kept.append(int(k)); used.update(cands[k])
        if len(kept) >= n or c > 50: return kept
        c += 1
ARMS = [("base", 0, ()), ("wrte.5", .5, ("WR", "TE")), ("wrte1", 1., ("WR", "TE")), ("all.5", .5, ("QB", "RB", "WR", "TE")), ("te1", 1., ("TE",)), ("wr.5", .5, ("WR",))]
W = int(sys.argv[1]); rows = []
B = pickle.load(open(f'{OUT}/pool_{W}_7.pkl', 'rb')); P = B['players']; M = B['matrix']; S = len(next(iter(M.values())))
for f in sorted(glob.glob(f'{OUT}/pool_{W}_*.pkl')):
    d = pickle.load(open(f, 'rb')); seed = d.get('seed', f)
    curve = {}
    for pos in ("QB", "RB", "WR", "TE"):
        xs = [i for i, p in P.items() if p['pos'] == pos and p['proj'] >= 3 and p['salary']]
        m, c = np.polyfit([P[i]['salary'] for i in xs], [P[i]['proj'] for i in xs], 1)
        for i in xs: curve[i] = m * P[i]['salary'] + c
    cands = d['cands']; act = lambda L: sum((P[i]['act'] or 0) for i in L if i in P)
    for nm, a, poss in ARMS:
        def draws(i):
            x = M.get(i); x = x if x is not None else np.full(S, P[i]['proj'], np.float32)
            if a and i in curve and P[i]['pos'] in poss and P[i]['proj'] > .5: x = x * np.float32(((1 - a) * P[i]['proj'] + a * curve[i]) / P[i]['proj'])
            return x
        cache = {}
        T = np.zeros((len(cands), S), np.float32)
        for k, L in enumerate(cands):
            for i in L:
                if i not in cache: cache[i] = draws(i)
                T[k] += cache[i]
        kept = select(cands, T.mean(1) + 3 * T.std(1)); pts = np.array([act(cands[k]) for k in kept])
        r = dict(week=W, seed=seed, arm=nm, top20=float(pts[:20].mean()), all50=float(pts.mean()), best20=float(pts[:20].max()), best50=float(pts.max()))
        if W in BARS: b = BARS[W]; r.update(gap1=float(pts.max() - b['first']), top1_20=int((pts[:20] >= b['top1']).sum()), top1_50=int((pts >= b['top1']).sum()), top01_50=int((pts >= b['top01']).sum()))
        rows.append(r); print(json.dumps(r), flush=True)
