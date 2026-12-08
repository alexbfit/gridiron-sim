"""Round 116 (Q93): classic entered 20 concentrated on fewer QBs. From each pool's kept 50 (builder order) and from the live
candidates re-ranked by k3 with the 35% cap: entered 20 = top 20 overall (base) vs top 20 restricted to lineups whose QB is among
the top 1 / 2 / 3 QBs by k3-weighted share of the kept 50 (fill from the candidates in k3 order if the kept 50 run short)."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
import pickle, glob, collections, json
import numpy as np
OUT = paths.cache('weekly'); BARS = {int(k): v for k, v in json.load(open(f'{OUT}/bars.json')).items()}
rows = []
for W in range(3, 14):
    B = pickle.load(open(f'{OUT}/pool_{W}_7.pkl', 'rb')); P = B['players']; M = B['matrix']; S = len(next(iter(M.values())))
    dr = lambda i: M[i] if i in M else np.full(S, P[i]['proj'], np.float32)
    for f in sorted(glob.glob(f'{OUT}/pool_{W}_*.pkl')):
        d = pickle.load(open(f, 'rb')); seed = d.get('seed'); C = d['cands']
        T = np.stack([sum(dr(i) for i in L) for L in C]); k3 = T.mean(1) + 3 * T.std(1); korder = list(np.argsort(-k3, kind='mergesort'))
        kl = [C[k] if not isinstance(k, list) else k for k in d['kept']]; idx = {tuple(sorted(L)): j for j, L in enumerate(C)}
        extra = [L for L in kl if tuple(sorted(L)) not in idx]
        if extra:
            C = list(C) + extra; T = np.vstack([T, np.stack([sum(dr(i) for i in L) for L in extra])]); k3 = T.mean(1) + 3 * T.std(1); korder = list(np.argsort(-k3, kind='mergesort')); idx = {tuple(sorted(L)): j for j, L in enumerate(C)}
        kept = [idx[tuple(sorted(L))] for L in kl]
        qb = lambda k: next(i for i in C[k] if P[i]['pos'] == 'QB')
        share = collections.Counter()
        for k in kept: share[qb(k)] += k3[k]
        tops = [q for q, _ in share.most_common()]
        act = lambda k: sum((P[i]['act'] or 0) for i in C[k])
        for nm, nq in (("base", 0), ("qb1", 1), ("qb2", 2), ("qb3", 3)):
            if nq == 0: e = kept[:20]
            else:
                ok = set(tops[:nq]); e = [k for k in kept if qb(k) in ok][:20]
                if len(e) < 20: e += [k for k in korder if qb(k) in ok and k not in e][:20 - len(e)]
            pts = np.array([act(k) for k in e]); r = dict(week=W, seed=seed, arm=nm, avg=float(pts.mean()), best=float(pts.max()))
            if W in BARS: b = BARS[W]; r.update(gap1=float(pts.max() - b['first']), top1=int((pts >= b['top1']).sum()), top01=int((pts >= b['top01']).sum()), third=int((pts >= b['third']).sum()))
            rows.append(r)
json.dump(rows, open('/tmp/rr/r116.json', 'w'))
for nm in ("base", "qb1", "qb2", "qb3"):
    for h, ws in (("tune", range(3, 9)), ("hold", range(9, 14))):
        X = [r for r in rows if r['arm'] == nm and r['week'] in ws]; Bs = {(r['week'], r['seed']): r for r in rows if r['arm'] == 'base'}
        dg = [r['gap1'] - Bs[(r['week'], r['seed'])]['gap1'] for r in X if 'gap1' in r]
        print(f"{nm:4} {h} n{len(X)} avg {np.mean([r['avg'] for r in X]):.1f} best {np.mean([r['best'] for r in X]):.1f} | gap1 {np.mean([r['gap1'] for r in X if 'gap1' in r]):.1f} (d {np.mean(dg):+.2f}, better {sum(x > 0 for x in dg)}/{len(dg)}) | top1% {sum(r.get('top1', 0) for r in X)} top0.1% {sum(r.get('top01', 0) for r in X)} top3 {sum(r.get('third', 0) for r in X)}")
