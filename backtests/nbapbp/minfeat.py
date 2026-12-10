"""Pre-lock minutes features from ESPN player_box 2024-2027 (all pre-game info only, except 'known out' = injury-reason DNP)."""
import sys, os, numpy as np, pandas as pd
sys.path.insert(0, os.path.expanduser('~/pbpnba')); import slate as SL
B = pd.concat([pd.read_parquet(f'/root/nbapbp/raw/player_box_{y}.parquet') for y in (2024, 2025, 2026, 2027)])
B = B[B.season_type.isin([2, 3])].copy()
B['date'] = pd.to_datetime(B.game_date).dt.strftime('%Y-%m-%d')
B['team'] = B.team_abbreviation.map(SL.dk); B['opp'] = B.opponent_team_abbreviation.map(SL.dk)
B['min'] = B.minutes.fillna(0).astype(float); B.loc[B.did_not_play, 'min'] = 0
B['inj_out'] = B.did_not_play & ~B.reason.fillna('').str.contains('COACH')
B['pos'] = B.athlete_position_abbreviation.fillna('F').str[0].map({'G': 'G', 'P': 'G', 'S': 'G', 'C': 'C'}).fillna('F')
B = B.sort_values(['athlete_id', 'game_date_time']).reset_index(drop=True)
g = B.groupby('athlete_id')
pl = B['min'].where(~B.did_not_play)            # played minutes or NaN
B['l10'] = g['min'].transform(lambda s: s.where(s > 0).shift().rolling(10, min_periods=1).mean())
B['l3'] = g['min'].transform(lambda s: s.where(s > 0).shift().rolling(3, min_periods=1).mean())
B['l1'] = g['min'].transform(lambda s: s.where(s > 0).shift().ffill())
B['ew'] = g['min'].transform(lambda s: s.where(s > 0).shift().ewm(halflife=5, ignore_na=True).mean())
B['l10all'] = g['min'].transform(lambda s: s.where(~B.loc[s.index, 'inj_out']).shift().rolling(10, min_periods=1).mean())
B['szn'] = B.groupby(['athlete_id', 'season'])['min'].transform(lambda s: s.where(s > 0).shift().expanding().mean())
B['gp_szn'] = B.groupby(['athlete_id', 'season'])['min'].transform(lambda s: (s > 0).shift().fillna(0).cumsum())
B['st10'] = g['starter'].transform(lambda s: s.astype(float).shift().rolling(10, min_periods=1).mean())
B['st1'] = g['starter'].transform(lambda s: s.astype(float).shift())
B['dnp10'] = g['did_not_play'].transform(lambda s: s.astype(float).shift().rolling(10, min_periods=1).mean())
# consecutive games missed just before this one (return from absence)
def miss_run(s):
    out = []; c = 0
    for v in s.values:
        out.append(c); c = c + 1 if v else 0
    return pd.Series(out, index=s.index)
B['missed_before'] = g['inj_out'].transform(miss_run)
# rest: team-level days since previous game, 3-in-4
T = B.drop_duplicates(['team', 'game_id'])[['team', 'game_id', 'game_date_time', 'date']].sort_values('game_date_time')
T['d'] = pd.to_datetime(T.date)
T['rest'] = T.groupby('team').d.diff().dt.days.clip(upper=5)
T['g4'] = T.groupby('team').d.transform(lambda s: [(s[(s > x - pd.Timedelta(days=4)) & (s <= x)]).size for x in s])
B = B.merge(T[['team', 'game_id', 'rest', 'g4']], on=['team', 'game_id'], how='left')
B = B.merge(T[['team', 'game_id', 'rest']].rename(columns={'team': 'opp', 'rest': 'orest'}), on=['opp', 'game_id'], how='left')
# lines
L = SL.lines()
def ln(r):
    x = L.get((r.date, frozenset((r.team, r.opp))))
    if x is None: return (np.nan, np.nan)
    h, a, hs, tot = x
    return ((hs if r.team == h else -hs), tot)
TL = B.drop_duplicates(['team', 'game_id'])[['team', 'opp', 'game_id', 'date']].copy()
TL[['spr', 'tot']] = TL.apply(lambda r: pd.Series(ln(r)), axis=1)
B = B.merge(TL[['team', 'game_id', 'spr', 'tot']], on=['team', 'game_id'], how='left')
B['aspr'] = B.spr.abs()
# teammates known out (injury DNP), weighted by their l10 (fill 0)
B['l10f'] = B.l10.fillna(0) * (B.l10all.fillna(0) > 8)
o = B[B.inj_out].groupby(['team', 'game_id'])
out_tot = o.l10f.sum().rename('out_min'); B = B.join(out_tot, on=['team', 'game_id']); B['out_min'] = B.out_min.fillna(0)
for p in 'GFC':
    s = B[B.inj_out & (B.pos == p)].groupby(['team', 'game_id']).l10f.sum().rename(f'out_{p}')
    B = B.join(s, on=['team', 'game_id']); B[f'out_{p}'] = B[f'out_{p}'].fillna(0)
B['out_same'] = np.select([B.pos == 'G', B.pos == 'F'], [B.out_G, B.out_F], B.out_C)
B['out_n'] = B.join(o.size().rename('n_out'), on=['team', 'game_id']).n_out.fillna(0)
# team minutes context: sum of l10 of available (non-injury-out) teammates
av = B[~B.inj_out].groupby(['team', 'game_id']).l10.sum().rename('team_l10'); B = B.join(av, on=['team', 'game_id'])
B['rank_l10'] = B[~B.inj_out].groupby(['team', 'game_id']).l10.rank(ascending=False)
B['home'] = (B.home_away == 'home').astype(int)
B['posn'] = B.pos.map({'G': 0, 'F': 1, 'C': 2})
B.to_parquet('/root/nbapbp/minfeat.parquet'); print(len(B), B[['l10', 'spr', 'rest', 'out_min', 'missed_before']].describe().T)
