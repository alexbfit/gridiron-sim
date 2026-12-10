import os, numpy as np, pandas as pd
O = os.path.expanduser('~/nbapbp')
A = pd.read_parquet(f'{O}/absence.parquet')
A = A[(A.amin > 0) & (A.mpg >= 4)].copy()
adj = {('G', 'F'), ('F', 'G'), ('F', 'C'), ('C', 'F')}
col = {'G': 'out_g', 'F': 'out_f', 'C': 'out_c'}
A['o_same'] = [r[col[r['pg']]] for r in A[['pg', 'out_g', 'out_f', 'out_c']].to_dict('records')]
def adjm(r):
    return sum(r[col[p]] for p in 'GFC' if (r['pg'], p) in adj)
A['o_adj'] = [adjm(r) for r in A[['pg', 'out_g', 'out_f', 'out_c']].to_dict('records')]
A['o_far'] = A.out_min - A.o_same - A.o_adj
A['mb'] = pd.cut(A.mpg, [0, 12, 20, 28, 34, 48], labels=False)
A['d'] = A.amin - A.mpg
fit = A[A.season <= 2025]; hold = A[A.season >= 2026]
# design: per mpg bin, coefficients on same/adj/far
def X(D):
    cols = []
    for b in range(5):
        m = (D.mb == b).astype(float)
        cols += [m * D.o_same, m * D.o_adj, m * D.o_far, m]
    return np.column_stack(cols)
beta, *_ = np.linalg.lstsq(X(fit), fit.d.values, rcond=None)
print('coef per mpg bin (same, adj, far, const):'); print(np.round(beta.reshape(5, 4), 3))
# placeholder: same-position share proportional to mpg among same-pos active teammates
def placeholder(D):
    out = np.zeros(len(D))
    for (gi, team), x in D.groupby(['gi', 'team']):
        for p in 'GFC':
            m = x.pg == p
            tot = x.loc[m, 'mpg'].sum()
            if tot > 0:
                out[D.index.get_indexer(x.index[m])] = x.loc[m, 'mpg'] / tot * x[col[p]].iloc[0]
    return out
for nm, D in (('fit 23-25', fit), ('hold 25-27', hold)):
    D = D.copy()
    D['p0'] = D.mpg
    D['p1'] = D.mpg + placeholder(D)
    D['p2'] = np.clip(D.mpg + X(D) @ beta, 0, 46)
    # minutes
    res = {k: (D[k] - D.amin).abs().mean() for k in ('p0', 'p1', 'p2')}
    # DK: dkpm * minutes, plus usage bump gamma fit on fit set later
    print(nm, 'teammate-games', len(D), 'events', D.gi.nunique(), 'minutes MAE  none %.2f  positional %.2f  fitted %.2f' % (res['p0'], res['p1'], res['p2']))
    for k in ('p0', 'p1', 'p2'):
        D['dk_' + k] = D[k] * D.dkpm
    sp = D.groupby('gi').apply(lambda x: pd.Series({k: x['dk_' + k].corr(x.adk, method='spearman') for k in ('p0', 'p1', 'p2')})).mean()
    print('   DK MAE none %.2f positional %.2f fitted %.2f | per-event Spearman %s' % tuple([(D['dk_' + k] - D.adk).abs().mean() for k in ('p0', 'p1', 'p2')] + [sp.round(4).to_dict()]))
    # per-minute bump: actual dk/min vs dkpm as function of out_dk share
    D['ratio'] = D.adk / D.amin.clip(lower=1) / D.dkpm.clip(lower=0.1)
    if nm.startswith('fit'):
        g = np.polyfit(D.out_dk / 100, D.ratio.clip(0, 3) - 1, 1); print('   dk/min bump per 100 DK pts out:', g.round(3))
np.save(f'{O}/redist_beta.npy', beta)
# slope-only (no selection constants): the part a news watcher would add on top of a pre-news minutes projection
b2 = beta.reshape(5, 4).copy(); b2[:, 3] = 0
for nm, D in (('fit 23-25', fit), ('hold 25-27', hold)):
    D = D.copy()
    D['p3'] = np.clip(D.mpg + X(D) @ b2.ravel(), 0, 46)
    D['p1'] = D.mpg + placeholder(D)
    D['ctl'] = D.mpg + X(D) @ np.where(np.arange(20) % 4 == 3, beta, 0)       # constants only
    D['p4'] = np.clip(D.mpg + X(D) @ beta, 0, 46)
    bump = 1 + 0.163 * D.out_dk / 100
    print(nm, 'slope-only minutes MAE %.2f (none %.2f, positional %.2f) | with constants: const-only %.2f full %.2f' % (
        (D.p3 - D.amin).abs().mean(), (D.mpg - D.amin).abs().mean(), (D.p1 - D.amin).abs().mean(), (D.ctl - D.amin).abs().mean(), (D.p4 - D.amin).abs().mean()))
    for k, extra in (('ctl', 1), ('p4', 1), ('p4', bump)):
        D['dk'] = D[k] * D.dkpm * extra
        print('   %s%s DK MAE %.2f Spearman %.4f' % (k, '+bump' if extra is not 1 else '', (D.dk - D.adk).abs().mean(), D.groupby('gi').apply(lambda x: x.dk.corr(x.adk, method='spearman')).mean()))
