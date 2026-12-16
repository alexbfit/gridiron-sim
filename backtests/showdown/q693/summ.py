import pickle, numpy as np, pandas as pd
R = pd.read_pickle('grade_rows.pkl'); ARMS = ('kd', 'w05', 'rb1', 'k2')
R['cls'] = np.select([R.room == 'SE', R.room == '2-5', R.room == '6-20', (R.room == '21-150') & (R.n == 20)], ['SE (1)', '2-5 max', '6-20 max', '20 in 150-max'], '150 in 150-max')
out = []
for c, d in R.groupby('cls'):
    p = {m: d.pivot_table(index=['game', 'cid', 'n', 'seed'], columns='arm', values=m, dropna=False) for m in ('usd', 'top1', 'top01')}
    cost = d[d.arm == 'base'].cost.sum() / 3
    for arm in ARMS:
        r = dict(cls=c, arm=arm, games=d.game.nunique(), rooms=d.cid.nunique(), cost=round(cost), base_usd=round(p['usd']['base'].sum() / 3))
        for m in ('usd', 'top1', 'top01'):
            gd = ((p[m][arm] - p[m]['base']).groupby('game').sum() / 3).fillna(0); b = np.random.default_rng(0)
            bs = [gd.iloc[b.integers(0, len(gd), len(gd))].sum() for _ in range(4000)]
            r[f'd{m}'] = f"{gd.sum():+.1f} [{np.quantile(bs, .025):+.1f}, {np.quantile(bs, .975):+.1f}]"
            if m == 'usd': r['dusd_xbest'] = round(gd.drop(gd.idxmax()).sum(), 1); r['games+/-'] = f"{(gd > 0).sum()}/{(gd < 0).sum()}"
        out.append(r)
pd.set_option('display.width', 250); T = pd.DataFrame(out); print(T.to_string(index=False)); T.to_csv('q693_summary.csv', index=False)
b = R[R.arm == 'base'].groupby('cls').apply(lambda d: pd.Series(dict(usd=d.usd.sum() / 3, cost=d.cost.sum() / 3, top1=d.top1.sum() / 3, top01=d.top01.sum() / 3)), include_groups=False)
print(b.round(1))
