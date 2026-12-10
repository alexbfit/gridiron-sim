"""Q543: split DK error into minutes x points-per-minute parts for SS and our raw possession sim (+ L10 minutes)."""
import os, sys, glob, pickle
sys.path.insert(0, os.path.expanduser('~/nbascripts')); sys.path.insert(0, os.path.expanduser('~/pbpnba'))
import numpy as np, pandas as pd
import nbalib as N, slate as SL
FIX = pickle.load(open(N.D + '/data/actuals_fixed.pkl', 'rb'))
pg = pd.read_parquet('/root/nbapbp/pg.parquet')
pg['date'] = pd.to_datetime(pg['date']).dt.strftime('%Y-%m-%d')
pg = pg.sort_values('date')
byA = {a: d[['date', 'min', 'dk', 'team']].to_numpy() for a, d in pg.groupby('athlete_id')}
teamdates = set(zip(pg['team'].map(SL.dk), pg['date']))
R = pd.DataFrame(index=[]);
rows = []
for s in N.slates():
    fn = f"/root/nbapbp/sims/{s['slate_id']}.npz"
    if not os.path.exists(fn): continue
    z = np.load(fn); ps = N.engine_players(s); f = FIX.get(s['slate_id'], {})
    raw = z['raw'].astype(np.float32).mean(1); rmin = z['rawmin']
    d0 = s['date']; d1 = str((pd.Timestamp(d0) + pd.Timedelta(days=1)).date())
    for k, p in enumerate(ps):
        sp = s['players'][p['si']]
        aid = SL.match(p['name'], p['team'], R)
        if aid is None or aid not in byA: continue
        H = byA[aid]
        hit = [r for r in H if r[0] in (d0, d1)]
        if hit: am = float(hit[0][1])
        elif (p['team'], d0) in teamdates or (p['team'], d1) in teamdates: am = 0.0
        else: continue
        prev = [r for r in H if r[0] < d0 and r[1] > 0][-10:]
        l10 = np.mean([r[1] for r in prev]) if prev else np.nan
        l10ppm = np.sum([r[2] for r in prev]) / max(np.sum([r[1] for r in prev]), 1) if prev else np.nan
        rows.append(dict(sid=s['slate_id'], date=d0, aid=aid, gdate=(hit[0][0] if hit else None), name=p['name'], team=p['team'], ss=p['proj'], ssmin=sp.get('minutes') or np.nan,
                         raw=raw[k], rawmin=rmin[k], act=f.get(p['si'], sp['actual'] or 0.0), amin=am, l10=l10, l10ppm=l10ppm))
D = pd.DataFrame(rows); D.to_parquet('/root/nbapbp/gap.parquet'); print(len(D), D.sid.nunique())
