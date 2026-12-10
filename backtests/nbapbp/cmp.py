"""Paired comparison of builder results: cmp.py A_s{1,2,3}.pkl vs B_s{1,2,3}.pkl.
usage: cmp.py <prefixA> <prefixB> [seeds=1,2,3] [kinds=big,mid,MME,SE]  (files ~/nbapbp/res/<prefix>_s<seed>.pkl)"""
import os, sys, pickle, collections
sys.path.insert(0, os.path.expanduser('~/nbascripts'))
import numpy as np
import nbalib as N, grade as G
RES = os.path.expanduser('~/nbapbp/res')
seeds = [int(x) for x in (sys.argv[3] if len(sys.argv) > 3 else '1,2,3').split(',')]
def parse(x):
    p, _, sd = x.partition(':')
    return p, ([int(y) for y in sd.split(',')] if sd else seeds)
(A, SA), (B, SB) = parse(sys.argv[1]), parse(sys.argv[2])
kinds = (sys.argv[4] if len(sys.argv) > 4 else 'big,mid,MME,SE').split(',')
S = {s['slate_id']: s for s in N.slates()}
def load(p, sd):
    fn = f'{RES}/{p}_s{sd}.pkl'
    if not os.path.exists(fn): fn += '.part'
    return pickle.load(open(fn, 'rb'))
rows = collections.defaultdict(dict)   # (kind, grp, sid) -> {arm: [metrics per seed]}
for arm, p, sds in (('A', A, SA), ('B', B, SB)):
    for sd in sds:
        res = load(p, sd)
        for sid, r in res.items():
            if r[1] is None: continue
            Ls = [c['si'] for c in r[1]]
            g = G.grade_lineups(sid, Ls)
            grp = 'FIT' if S[sid]['date'] < '2025-08' else 'HOLD'
            for k, v in g.items():
                if k not in kinds: continue
                rows[(k, grp, sid)].setdefault(arm, {})[sd] = np.array([v['top1'] / v['n'], v['top01'] / v['n'], v['top3'], v['prize'], v['fee'], np.log10(v['bestpct']), v['n']])
out = collections.defaultdict(list)
for (k, grp, sid), d in rows.items():
    if 'A' not in d or 'B' not in d: continue
    if len(d['A']) < len(SA) or len(d['B']) < len(SB): continue
    a = np.mean(list(d['A'].values()), 0); b = np.mean(list(d['B'].values()), 0)
    out[(k, grp)].append((sid, a, b))
rng = np.random.default_rng(0)
print(f'A={A}{SA} B={B}{SB}')
for (k, grp), v in sorted(out.items()):
    a = np.array([x[1] for x in v]); b = np.array([x[2] for x in v]); d = a - b
    bs = np.array([d[rng.integers(0, len(d), len(d))].mean(0) for _ in range(2000)])
    se = bs.std(0)
    roiA = a[:, 3].sum() / a[:, 4].sum() - 1; roiB = b[:, 3].sum() / b[:, 4].sum() - 1
    bsr = []
    for _ in range(1000):
        ix = rng.integers(0, len(d), len(d)); bsr.append(a[ix, 3].sum() / a[ix, 4].sum() - b[ix, 3].sum() / b[ix, 4].sum())
    print(f'{k:4s} {grp:4s} slates {len(v):3d} | top1% A {a[:,0].mean()*100:.2f} B {b[:,0].mean()*100:.2f} d {d[:,0].mean()*100:+.2f}±{se[0]*100:.2f}'
          f' | top0.1% A {a[:,1].mean()*100:.3f} B {b[:,1].mean()*100:.3f} d {d[:,1].mean()*100:+.3f}±{se[1]*100:.3f}'
          f' | top3/seed A {a[:,2].sum():.1f} B {b[:,2].sum():.1f} | ROI A {roiA*100:+.1f}% B {roiB*100:+.1f}% d {(roiA-roiB)*100:+.1f}±{np.std(bsr)*100:.1f}'
          f' | log10 best d {d[:,5].mean():+.3f}±{se[5]:.3f}')
