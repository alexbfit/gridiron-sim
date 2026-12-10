import numpy as np, pandas as pd
from scipy.stats import spearmanr
D = pd.read_parquet('/root/nbapbp/gap.parquet')
D = D[D.ssmin.notna() & (D.ssmin > 0)].copy()
D['season'] = np.where(D.date < '2025-08', '24-25', np.where(D.date < '2026-08', '25-26', '26-27'))
D['appm'] = np.where(D.amin > 0, D.act / D.amin.clip(lower=1e-9), 0)
D['ssppm'] = D.ss / D.ssmin
D['rawppm'] = D.raw / D.rawmin.clip(lower=.5)
D['typ'] = pd.cut(D.ssmin, [0, 20, 28, 99], labels=['bench<20', 'rot20-28', 'start28+'])
D['news'] = (D.ssmin - D.l10).abs() > 6
def wg(d, col):  # mean within-slate Spearman
    return d.groupby('sid').apply(lambda x: spearmanr(x[col], x.act)[0] if len(x) > 5 else np.nan).mean()
def report(d, lab):
    out = []
    for nm, mp, rp in (('SS', 'ssmin', 'ssppm'), ('ours', 'rawmin', 'rawppm')):
        mp_, rp_, ma, ra = d[mp].values, d[rp].values, d.amin.values, d.appm.values
        e = mp_ * rp_ - d.act.values
        em = (mp_ - ma) * rp_           # minutes part
        er = ma * (rp_ - ra)             # per-minute part
        mse = (e ** 2).mean(); vm = (em ** 2).mean(); vr = (er ** 2).mean(); cv = 2 * (em * er).mean()
        x = d.assign(p=mp_ * rp_, om=ma * rp_, orr=mp_ * ra)
        out.append(dict(grp=lab, src=nm, n=len(d), rmse=np.sqrt(mse), min_share=vm / mse, ppm_share=vr / mse, cov_share=cv / mse,
                        sp=wg(x, 'p'), sp_oracle_min=wg(x, 'om'), sp_oracle_ppm=wg(x, 'orr')))
    return out
res = []
for se, d in D.groupby('season'):
    res += report(d, se)
    for t, dd in d.groupby('typ', observed=True): res += report(dd, f'{se} {t}')
    res += report(d[d.news], f'{se} news'); res += report(d[d.amin == 0], f'{se} DNP')
pd.set_option('display.width', 250); pd.set_option('display.max_rows', 200)
print(pd.DataFrame(res).round(3).to_string(index=False))
# minutes source comparison
for se, d in D.groupby('season'):
    dd = d[d.l10.notna()]
    print(se, 'min MAE ss %.2f rawmin %.2f l10 %.2f' % ((dd.ssmin - dd.amin).abs().mean(), (dd.rawmin - dd.amin).abs().mean(), (dd.l10 - dd.amin).abs().mean()),
          ' DNP rate %.3f' % (d.amin == 0).mean(),
          ' ppm-on-played SS r %.3f raw r %.3f l10 r %.3f' % tuple(np.corrcoef(dd[dd.amin >= 12][c], dd[dd.amin >= 12].appm)[0, 1] for c in ('ssppm', 'rawppm', 'l10ppm')))
print('\n== independent-minutes arms (within-slate Spearman; rows with l10)')
for se, d in D.groupby('season'):
    d = d[d.l10.notna()].copy()
    for nm, a, b in (('SSmin x SSppm', 'ssmin', 'ssppm'), ('SSmin x rawppm', 'ssmin', 'rawppm'), ('L10 x SSppm', 'l10', 'ssppm'), ('L10 x rawppm', 'l10', 'rawppm'), ('L10 x L10ppm', 'l10', 'l10ppm')):
        d['p'] = d[a] * d[b]; print(se, f'{nm:16s} sp {wg(d, "p"):.3f}  MAE {(d.p - d.act).abs().mean():.2f}')
