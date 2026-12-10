import numpy as np, pandas as pd
from scipy.stats import spearmanr
D = pd.read_parquet('/root/nbapbp/gap.parquet'); D = D[D.ssmin.notna() & (D.ssmin > 0)].copy()
Pm = pd.read_parquet('/root/nbapbp/minpred.parquet')
Pm['aid'] = Pm.athlete_id.astype(D.aid.dtype)
D['d1'] = (pd.to_datetime(D.date) + pd.Timedelta(days=1)).dt.strftime('%Y-%m-%d')
cols = [c for c in Pm.columns if c.startswith('p_')]
a = D.merge(Pm[['aid', 'date'] + cols], on=['aid', 'date'], how='left')
b = D.merge(Pm[['aid', 'date'] + cols].rename(columns={'date': 'd1'}), on=['aid', 'd1'], how='left')
for c in cols: a[c] = a[c].fillna(b[c])
D = a; print('rows', len(D), 'with pred', D[cols[0]].notna().mean().round(3))
D = D[D[cols[0]].notna()].copy()
D['season'] = np.where(D.date < '2025-08', '24-25', np.where(D.date < '2026-08', '25-26', '26-27'))
D['ssppm'] = D.ss / D.ssmin; D['rawppm'] = D.raw / D.rawmin.clip(lower=.5)
def wg(d, col): return d.groupby('sid').apply(lambda x: spearmanr(x[col], x.act)[0] if len(x) > 5 else np.nan).mean()
for se, d in D.groupby('season'):
    d = d.copy(); print(f'\n{se} n={len(d)}')
    for m in ['ssmin', 'l10'] + cols:
        mm = d[m].fillna(d.ssmin)
        for pp in ('rawppm', 'ssppm'):
            d['p'] = mm * d[pp]
            print(f'  {m:12s} x {pp:6s} minMAE {(mm - d.amin).abs().mean():.2f}  sp {wg(d, "p"):.3f}  dkMAE {(d.p - d.act).abs().mean():.2f}')
    for w in (0.5,):
        mm = w * d['p_+all'] + (1 - w) * d.ssmin; d['p'] = mm * d.rawppm
        print(f'  50/50 ours+SS min x rawppm minMAE {(mm - d.amin).abs().mean():.2f} sp {wg(d, "p"):.3f}')
print('\n== where we lose vs SS (all seasons; minutes abs err ours(+all+st) - SS, and n)')
D['typ'] = pd.cut(D.ssmin, [0, 12, 20, 28, 34, 99]); D['dnp'] = D.amin == 0
D['stl'] = pd.cut(D.l10.fillna(0) - D.ssmin, [-99, -6, -2, 2, 6, 99])
for k in ('typ', 'dnp', 'stl'):
    print(D.groupby(k, observed=True).apply(lambda x: pd.Series(dict(n=len(x), ss=(x.ssmin - x.amin).abs().mean(), ours=(x['p_+all+st'] - x.amin).abs().mean(), bias_ss=(x.ssmin - x.amin).mean(), bias_ours=(x['p_+all+st'] - x.amin).mean()))).round(2))
