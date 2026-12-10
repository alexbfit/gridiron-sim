import numpy as np, pandas as pd, lightgbm as lgb, sys
from scipy.stats import spearmanr
B = pd.read_parquet('/root/nbapbp/minfeat.parquet')
F0 = ['l10', 'l3', 'l1', 'ew', 'l10all', 'szn', 'gp_szn', 'st10', 'st1', 'dnp10', 'missed_before', 'team_l10', 'rank_l10', 'posn', 'home']
FS = {'base': F0,
      '+out': F0 + ['out_min', 'out_same', 'out_n', 'out_G', 'out_F', 'out_C'],
      '+out+spr': F0 + ['out_min', 'out_same', 'out_n', 'out_G', 'out_F', 'out_C', 'spr', 'aspr', 'tot'],
      '+all': F0 + ['out_min', 'out_same', 'out_n', 'out_G', 'out_F', 'out_C', 'spr', 'aspr', 'tot', 'rest', 'g4', 'orest'],
      '+all+st': F0 + ['out_min', 'out_same', 'out_n', 'out_G', 'out_F', 'out_C', 'spr', 'aspr', 'tot', 'rest', 'g4', 'orest', 'stnow']}
B['stnow'] = B.starter.astype(float)
M = B[~B.inj_out & B.l10.notna()].copy()
P = {}
for test in (2025, 2026, 2027):
    tr = M[M.season < test]; te = M[M.season == test]
    for nm, F in FS.items():
        m = lgb.LGBMRegressor(n_estimators=400, learning_rate=0.03, num_leaves=31, min_child_samples=100, subsample=0.8, subsample_freq=1, colsample_bytree=0.8, verbose=-1)
        m.fit(tr[F], tr['min'])
        P[(test, nm)] = pd.Series(m.predict(te[F]), index=te.index)
        e = (P[(test, nm)] - te['min']).abs().mean()
        print(test, nm, 'all-games MAE %.3f  (l10all %.3f)' % (e, (te.l10all - te['min']).abs().mean()), flush=True)
    if test == 2027:
        imp = pd.Series(m.booster_.feature_importance('gain'), index=FS['+all+st']).sort_values(ascending=False); print((imp / imp.sum()).round(3).head(20))
for nm in FS: M['p_' + nm] = pd.concat([P[(t, nm)] for t in (2025, 2026, 2027)])
for nm in ('+all', '+all+st'):
    sm = M.groupby(['team', 'game_id'])['p_' + nm].transform('sum'); M['p_' + nm + 'N'] = M['p_' + nm] * 241.5 / sm
    print(nm, 'team sum mean %.1f sd %.1f' % (sm.mean(), sm.std()))
FS = dict(FS, **{'+allN': 0, '+all+stN': 0})
M[['athlete_id', 'date', 'season', 'team', 'game_id', 'min'] + ['p_' + n for n in FS]].to_parquet('/root/nbapbp/minpred.parquet')
