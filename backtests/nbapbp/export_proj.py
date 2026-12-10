"""Export model-minutes projections for every SS-projected player on all slates (for builder-track pick replay)."""
import os, sys, pickle, numpy as np, pandas as pd
sys.path.insert(0, os.path.expanduser('~/nbascripts')); sys.path.insert(0, os.path.expanduser('~/pbpnba'))
import nbalib as N, slate as SL
B = pd.read_parquet('/root/nbapbp/minfeat.parquet')
# L10 DK per minute (pre-game)
dd = lambda c: B[c].fillna(0).astype(float)
reb = dd('rebounds'); cats = np.stack([dd('points'), reb, dd('assists'), dd('steals'), dd('blocks')], 1)
B['dkp'] = dd('points') + 1.25 * reb + 1.5 * dd('assists') + 2 * dd('steals') + 2 * dd('blocks') - 0.5 * dd('turnovers') + 0.5 * dd('three_point_field_goals_made') \
           + 1.5 * ((cats >= 10).sum(1) >= 2) + 3 * ((cats >= 10).sum(1) >= 3)
B = B.sort_values(['athlete_id', 'game_date_time'])
g = B.groupby('athlete_id')
pmin = B['min'].where(B['min'] > 0); pdk = B.dkp.where(B['min'] > 0)
B['s_dk'] = pdk.groupby(B.athlete_id).transform(lambda s: s.shift().rolling(10, min_periods=1).sum())
B['s_mn'] = pmin.groupby(B.athlete_id).transform(lambda s: s.shift().rolling(10, min_periods=1).sum())
B['l10ppm'] = B.s_dk / B.s_mn
P = pd.read_parquet('/root/nbapbp/minpred.parquet')
B = B.merge(P[['athlete_id', 'date', 'p_+all+st', 'p_+all']], on=['athlete_id', 'date'], how='left')
key = {(a, d): r for a, d, r in zip(B.athlete_id, B.date, B[['inj_out', 'p_+all+st', 'p_+all', 'l10', 'l10ppm']].itertuples(index=False))}
R = pd.DataFrame(index=[]); rows = []; miss = 0
for s in N.slates():
    d0 = s['date']; d1 = str((pd.Timestamp(d0) + pd.Timedelta(days=1)).date())
    for si, p in enumerate(s['players']):
        if not (p.get('proj') or 0) > 0: continue
        aid = SL.match(p['name'], p['team'], R)
        r = key.get((aid, d0)) or key.get((aid, d1)) if aid is not None else None
        ssmin = p.get('minutes') or np.nan; ssppm = p['proj'] / ssmin if ssmin and ssmin > 0 else np.nan
        if r is None:
            miss += 1; m1 = m0 = 0.0; l10ppm = np.nan; src = 'nohist'
        elif r.inj_out:
            m1 = m0 = 0.0; l10ppm = r.l10ppm; src = 'inj_out'
        else:
            m1 = r[1] if r[1] == r[1] else (r.l10 if r.l10 == r.l10 else 0.0); m0 = r[2] if r[2] == r[2] else m1
            m1, m0 = max(m1, 0.0), max(m0, 0.0); l10ppm = r.l10ppm; src = 'model' if r[1] == r[1] else 'l10'
        lp = max(l10ppm, 0.0) if l10ppm == l10ppm else (ssppm if ssppm == ssppm else 0.0)   # rare fallback
        sp = ssppm if ssppm == ssppm else lp
        rows.append(dict(slate_id=s['slate_id'], si=si, proj=p['proj'], minutes=ssmin, model_min=m1, model_min_nostart=m0,
                         proj_model_ssppm=m1 * sp, proj_model_l10ppm=m1 * lp, proj_model_l10ppm_nostart=m0 * lp, src=src))
D = pd.DataFrame(rows)
os.makedirs('/mnt/project-files/research/nba/proj/', exist_ok=True)
D.to_csv('/mnt/project-files/research/nba/proj/model_minutes_proj.csv.gz', index=False)
print(len(D), D.slate_id.nunique(), D.src.value_counts().to_dict())
print(D[['proj', 'proj_model_ssppm', 'proj_model_l10ppm']].describe().round(2))
