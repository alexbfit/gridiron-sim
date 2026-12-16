"""Q693 grade: each lead arm vs live near97 on the 534 real rooms, by room type, paired per room and seed; game-bootstrap CIs."""
import pickle, numpy as np, pandas as pd
D = pickle.load(open('sd26.pkl', 'rb')); O = pickle.load(open('lab.pkl', 'rb'))
ARMS = ('base', 'kd', 'w05', 'rb1', 'k2')


def payout(s, pts, pay):
    r = (pts > s + 1e-6).sum(); k = (np.abs(pts - s) <= 1e-6).sum(); p = np.concatenate([pay, np.zeros(k + 2)])
    return p[r:r + k + 1].mean()


def reserve(base, lst, n, frac):
    m = int(round(frac * n)); pk = list(base[:n]); s = set(lst.tolist()); c = sum(j in s for j in pk)
    if c >= m or m == 0: return pk
    add = [j for j in lst if j not in set(pk)][:m - c]; drop = [j for j in reversed(pk) if j not in s][:len(add)]
    return [j for j in pk if j not in set(drop)] + add


def kind(m): return 'SE' if m == 1 else '2-5' if m <= 5 else '6-20' if m <= 20 else '21-150'


rows = []
for rm in D['recs']:
    g = D['slates'][rm['slate']]['g']; act = dict(zip(g.pid, g.act.fillna(0))); pts, pay, N = rm['pts'], rm['pay'], rm['N']
    q01 = pts[max(0, int(np.ceil(.01 * N)) - 1)]; q001 = pts[max(0, int(np.ceil(.001 * N)) - 1)]
    ns = [min(rm['mpu'], 20)] + ([150] if rm['mpu'] >= 150 else [])
    for seed in (1, 2, 3):
        o = O[(rm['slate'], seed)]; L = o['L']; nm = o['names']; a = np.array([act.get(k, 0) for k in nm])
        for n in ns:
            pk = dict(base=o['base'][:n], kd=o['kd'][:n], w05=o['w05'][:n], rb1=reserve(o['base'], o['rb1_list'], n, .2), k2=reserve(o['base'], o['k2_list'], n, .1))
            for arm, ix in pk.items():
                ix = np.asarray(ix); sc = 1.5 * a[L[ix, 0]] + a[L[ix, 1:]].sum(1); p = np.array([payout(s, pts, pay) for s in sc])
                cop = sum(rm['keys'].get((nm[l[0]],) + tuple(sorted(nm[x] for x in l[1:])), 0) for l in L[ix]) / n
                rows.append(dict(cid=rm['cid'], game=rm['game'], room=kind(rm['mpu']), N=N, n=n, seed=seed, arm=arm, usd=p.sum(), cost=n * rm['fee'],
                                 top1=int((sc >= q01).sum()) if N >= 100 else np.nan, top01=int((sc >= q001).sum()) if N >= 1000 else np.nan, copies=cop))
R = pd.DataFrame(rows); R.to_pickle('grade_rows.pkl')
pd.set_option('display.width', 250)
out = []
for (room, n), d in R.groupby(['room', 'n']):
    p = {m: d.pivot_table(index=['game', 'cid', 'seed'], columns='arm', values=m, dropna=False).reindex(columns=list(ARMS)) for m in ('usd', 'top1', 'top01', 'copies')}
    cost = d[d.arm == 'base'].cost.sum() / 3
    for arm in ARMS:
        r = dict(room=room, n=n, arm=arm, games=d.game.nunique(), rooms=d.cid.nunique(), cost=cost, usd=p['usd'][arm].sum() / 3,
                 roi=p['usd'][arm].sum() / 3 / cost - 1 if cost else np.nan, top1=p['top1'][arm].sum() / 3, top01=p['top01'][arm].sum() / 3, copies=p['copies'][arm].mean())
        if arm != 'base':
            for m in ('usd', 'top1', 'top01'):
                gd = (p[m][arm] - p[m]['base']).groupby('game').sum() / 3
                if gd.isna().all(): continue
                gd = gd.fillna(0); b = np.random.default_rng(0); bs = [gd.iloc[b.integers(0, len(gd), len(gd))].sum() for _ in range(2000)]
                r[f'd_{m}'] = gd.sum(); r[f'd_{m}_lo'] = np.quantile(bs, .025); r[f'd_{m}_hi'] = np.quantile(bs, .975)
                if m == 'usd':
                    best = (p['usd'][arm].groupby('game').sum()).idxmax(); r['d_usd_xbest'] = gd.drop(best).sum()
            sd_ = (p['usd']['base'].unstack('seed')); r['redraw_usd_sd'] = float((sd_[1] - sd_[2]).groupby('game').sum().std()) if 2 in sd_ else np.nan
        out.append(r)
T = pd.DataFrame(out).round(2); T.to_csv('q693_table.csv', index=False)
print(T.to_string())
