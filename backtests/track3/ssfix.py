"""T3-78: SaberSim solved actuals: QB and DST are not identified (every lineup has 1 QB + 1 DST, so QB+c / DST-c fits the same
lineup totals). Estimate c per lab as median(nflverse DK QB pts - solved act) and write P[i]['act_fix']. Lineup totals unchanged."""
import pickle,glob,sys,numpy as np,pandas as pd
def dkqb(r):
    p=.04*r.passing_yards+4*r.passing_tds-r.passing_interceptions+.1*r.rushing_yards+6*r.rushing_tds+r.receptions+.1*r.receiving_yards+6*r.receiving_tds
    p+=3*(r.passing_yards>=300)+3*(r.rushing_yards>=100)-(r.sack_fumbles_lost+r.rushing_fumbles_lost)+2*(r.passing_2pt_conversions+r.rushing_2pt_conversions)
    return p
ps={y:pd.read_csv(f'cache/ps{y}w.csv',low_memory=False) for y in (2024,2025)}
out=[]
for f in sorted(glob.glob('cache/sabersim/lab_*.pkl')):
    L=pickle.load(open(f,'rb')); y=int(L['date'][:4]); dt=pd.Timestamp(L['date'])
    d=ps[y]; d=d[(d.position=='QB')&(d.season_type=='REG')]
    # week by date: Sunday of week 1 2024 = 2024-09-08, 2025 = 2025-09-07
    w1=pd.Timestamp('2024-09-08' if y==2024 else '2025-09-07'); wk=(dt-w1).days//7+1
    d=d[d.week==wk].fillna(0); m=dict(zip(d.player_display_name,d.apply(dkqb,axis=1)))
    diffs=[m[p['name']]-p['act'] for p in L['P'].values() if p['pos']=='QB' and p['name'] in m and np.isfinite(p['act'])]
    c=float(np.median(diffs)) if len(diffs)>=5 else np.nan
    spread=float(np.median(np.abs(np.array(diffs)-c))) if len(diffs)>=5 else np.nan
    for p in L['P'].values():
        p['act_fix']=p['act']+(c if p['pos']=='QB' else -c if p['pos']=='DST' else 0) if np.isfinite(c) else p['act']
    L['qb_shift']=c
    if '--write' in sys.argv: pickle.dump(L,open(f,'wb'))
    out.append((L['date'],L['cid'],wk,len(diffs),round(c,2),round(spread,2)))
for o in out: print(*o)
