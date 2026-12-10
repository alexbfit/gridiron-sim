"""Round 120: classic re-rank with a shared game-pace factor per game (showdown/gfactor.py logic, target opponent offense corr
0.22; also 0.15). Each pool's live candidates re-ranked by k3 with the 35% cap (as r105). Weeks 3-13, seeds 7/11/13."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "showdown"))
import pickle, glob, collections, json
import numpy as np
import gfactor
def select(cands, key, n=50, cap=18):
    order = np.argsort(-key, kind='mergesort'); c = cap
    while True:
        used, kept = collections.Counter(), []
        for k in order:
            if len(kept) >= n: break
            if all(used[i] < c for i in cands[k]): kept.append(int(k)); used.update(cands[k])
        if len(kept) >= n or c > 50: return kept
        c += 1
OUT = paths.cache('weekly'); BARS = {int(k): v for k, v in json.load(open(f'{OUT}/bars.json')).items()}
W = int(sys.argv[1]); rows = []
B = pickle.load(open(f'{OUT}/pool_{W}_7.pkl', 'rb')); P = B['players']; M = B['matrix']; S = len(next(iter(M.values())))
ids = [i for i in P if i in M]; col = {i: k for k, i in enumerate(ids)}; X0 = np.stack([np.asarray(M[i], np.float32) for i in ids], 1)
pl = [dict(team=P[i]['team'], pos=P[i]['pos']) for i in ids]
games = collections.defaultdict(list)
for k, i in enumerate(ids): games[P[i]['game']].append(k)
mats = {"base": X0}
for tg in (0.15, 0.22):
    X = X0.copy(); bs = []
    for gi, (g, idx) in enumerate(sorted(games.items())):
        if len({pl[k]['team'] for k in idx}) < 2: continue
        Y, b, c0, c1 = gfactor.apply(X0, pl, tg, seed=1000 * W + gi, idx=idx); X[:, idx] = Y[:, idx]; bs.append((c0, c1))
    mats[f"gf{tg}"] = X; print(W, tg, "corr before %.3f after %.3f" % tuple(np.mean(bs, 0)), flush=True)
for f in sorted(glob.glob(f'{OUT}/pool_{W}_*.pkl')):
    d = pickle.load(open(f, 'rb')); seed = d.get('seed', f); C = d['cands']; act = lambda L: sum((P[i]['act'] or 0) for i in L if i in P)
    for nm, X in mats.items():
        T = np.stack([sum(X[:, col[i]] if i in col else np.full(S, P[i]['proj'], np.float32) for i in L) for L in C])
        kept = select(C, T.mean(1) + 3 * T.std(1)); pts = np.array([act(C[k]) for k in kept])
        r = dict(week=W, seed=seed, arm=nm, top20=float(pts[:20].mean()), all50=float(pts.mean()), best20=float(pts[:20].max()), best50=float(pts.max()))
        if W in BARS: b = BARS[W]; r.update(gap1=float(pts.max() - b['first']), gap1_20=float(pts[:20].max() - b['first']), top1_50=int((pts >= b['top1']).sum()), top01_50=int((pts >= b['top01']).sum()), top01_20=int((pts[:20] >= b['top01']).sum()))
        print(json.dumps(r), flush=True)
