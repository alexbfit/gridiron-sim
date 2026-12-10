"""Absence events: team-games where a player with >= 20 mpg over his last 10 team games (played >= 6 of them) did not play.
For each teammate who has history: as-of last-10 mpg, last-10 DK/min, pos group, whether he played, actual min/dk.
Output ~/nbapbp/absence.parquet (one row per teammate per event, with the absent players' info)."""
import os, numpy as np, pandas as pd
O = os.path.expanduser('~/nbapbp')
P = pd.read_parquet(f'{O}/pg.parquet'); G = pd.read_parquet(f'{O}/games.parquet')
P = P.merge(G[['gi', 'stype']], on='gi'); P = P[P.stype.isin([2, 3])]
P['pg'] = P.pos.fillna('F').map(lambda s: 'C' if 'C' in s else ('G' if 'G' in s else 'F'))
# team game index per season
tg = P.drop_duplicates(['gi', 'team_id'])[['gi', 'team_id', 'season', 'date']].sort_values('date')
tg['tgn'] = tg.groupby(['season', 'team_id']).cumcount()
P = P.merge(tg[['gi', 'team_id', 'tgn']], on=['gi', 'team_id'])
rows = []
for (season, team), d in P.groupby(['season', 'team_id']):
    games = sorted(d.tgn.unique())
    by = {k: x.set_index('athlete_id') for k, x in d.groupby('tgn')}
    for g in games:
        if g < 10: continue
        prev = pd.concat([by[k] for k in range(g - 10, g) if k in by])
        st = prev.groupby('athlete_id').agg(m10=('min', 'sum'), dk10=('dk', 'sum'), gp=('min', lambda x: (x > 0).sum()), pg=('pg', 'last'), name=('name', 'last'))
        st['mpg'] = st.m10 / 10; st['dkpm'] = st.dk10 / st.m10.clip(lower=1)
        cur = by[g]
        played = set(cur.index[cur['min'] > 0])
        roster = st[st.gp >= 1]
        out = roster[(roster.mpg >= 20) & (roster.gp >= 6) & (~roster.index.isin(played))]
        if not len(out): continue
        gi = int(cur.gi.iloc[0])
        out_min = out.mpg.sum(); out_pg = ','.join(out.pg); out_dk = (out.mpg * out.dkpm).sum()
        for aid, r in roster[~roster.index.isin(out.index)].iterrows():
            a = cur.loc[aid] if aid in cur.index else None
            if isinstance(a, pd.DataFrame): a = a.iloc[0]
            rows.append(dict(season=season, team=team, gi=gi, aid=aid, name=r['name'], pg=r.pg, mpg=r.mpg, dkpm=r.dkpm, gp=r.gp,
                             out_n=len(out), out_min=out_min, out_pg=out_pg, out_dk=out_dk,
                             out_g=float(out.mpg[out.pg == 'G'].sum()), out_f=float(out.mpg[out.pg == 'F'].sum()), out_c=float(out.mpg[out.pg == 'C'].sum()),
                             amin=float(a['min']) if a is not None else 0.0, adk=float(a['dk']) if a is not None else 0.0))
A = pd.DataFrame(rows); A.to_parquet(f'{O}/absence.parquet')
print(len(A), A.gi.nunique(), A.groupby('season').gi.nunique().to_dict())
