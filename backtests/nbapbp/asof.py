"""As-of (strictly before date) player and team rates from ESPN box + pbp counts, exponentially weighted by days
(half-life HL days; earlier seasons x SEASON_W), shrunk to position priors (G/F/C) computed on the same data."""
import os, numpy as np, pandas as pd
O = os.path.expanduser('~/nbapbp')
HL = 75.0; SEASON_W = 0.6
_P = None

def season_of(date):
    y, m = int(date[:4]), int(date[5:7])
    return y + 1 if m >= 8 else y

def load():
    global _P
    if _P is not None: return _P
    P = pd.read_parquet(f'{O}/pg.parquet'); G = pd.read_parquet(f'{O}/games.parquet')
    P = P.merge(G[['gi', 'nper', 'stype']], on='gi')
    P = P[P.team.isin(['EAST', 'WEST', 'STARS', 'STRIPES', 'WORLD', 'CAN', 'CHK', 'KEN', 'SHQ']) == False]
    gm = 48 + 5 * (P.nper - 4).clip(lower=0)
    P['gmin'] = gm
    t = P.groupby(['gi', 'team_id'])[['fga', 'orb', 'drb', 'tov', 'fta_b', 'fgm', 'pts']].sum().reset_index()
    t['poss'] = t.fga - t.orb + t.tov + 0.44 * t.fta_b
    o = t.rename(columns={c: 'o_' + c for c in ['fga', 'orb', 'drb', 'tov', 'fta_b', 'fgm', 'pts', 'poss', 'team_id']})
    tt = t.merge(o, on='gi'); tt = tt[tt.team_id != tt.o_team_id]
    tt['tposs'] = (tt.poss + tt.o_poss) / 2
    P = P.merge(tt[['gi', 'team_id', 'tposs', 'orb', 'drb', 'o_orb', 'o_drb', 'pts', 'o_pts', 'o_team_id']].rename(
        columns={'orb': 't_orb', 'drb': 't_drb', 'pts': 't_pts'}), on=['gi', 'team_id'])
    share = P['min'] / P.gmin
    P['pon'] = share * P.tposs                      # on-court possessions (offence = defence)
    P['orb_opp'] = share * (P.t_orb + P.o_drb); P['drb_opp'] = share * (P.t_drb + P.o_orb)
    P['fga2'] = P.fga - P.tpa; P['fgm2b'] = P.fgm - P.tpm
    P['pg'] = P.pos.fillna('F').map(lambda s: 'C' if 'C' in s else ('G' if 'G' in s else 'F'))
    P['dnum'] = (pd.to_datetime(P.date) - pd.Timestamp('2020-01-01')).dt.days
    _P = P
    return P

SUMS = ['pon', 'min', 'fga2', 'fgm2b', 'tpa', 'tpm', 'sh2', 'sh3', 'bon', 'and1', 'tov', 'ast', 'stl', 'blk', 'orb', 'drb',
        'orb_opp', 'drb_opp', 'ftm_b', 'fta_b', 'ast2', 'ast3', 'pf_sh', 'pf_nsh', 'pf_off', 'fgm', 'dk']

def asof(date):
    P = load()
    h = P[P.date < date]
    dn = (pd.Timestamp(date) - pd.Timestamp('2020-01-01')).days
    w = 0.5 ** ((dn - h.dnum) / HL) * np.where(h.season == season_of(date), 1.0, SEASON_W)
    h = h.assign(w=w)
    X = h[SUMS].mul(h.w, axis=0)
    X['athlete_id'] = h.athlete_id.values; X['pg'] = h.pg.values; X['games'] = h.w.values
    X['last_team'] = h.team.values; X['last_date'] = h.date.values
    agg = X.groupby('athlete_id')[SUMS + ['games']].sum()
    last = h.sort_values('date').groupby('athlete_id')[['team', 'pg', 'name']].last()
    agg = agg.join(last)
    # recent (unweighted last 10 games) minutes and minutes SD
    rec = h.sort_values('date').groupby('athlete_id').tail(10).groupby('athlete_id')['min'].agg(['mean', 'std'])
    agg['min10'] = rec['mean']; agg['minsd10'] = rec['std']
    pri = agg.groupby('pg')[SUMS].sum()
    R = pd.DataFrame(index=agg.index)
    def rate(num, den, k, by='pon'):
        prior = (pri[num] / pri[den]).reindex(agg.pg).values
        return (agg[num].values + k * prior) / (agg[den].values + k)
    K = 300.0
    for c in ['fga2', 'tpa', 'sh2', 'sh3', 'bon', 'tov', 'ast', 'stl', 'blk', 'pf_sh', 'pf_nsh', 'pf_off', 'ast2', 'dk']:
        R[c] = rate(c, 'pon', K)
    R['fg2'] = rate('fgm2b', 'fga2', 40); R['fg3'] = rate('tpm', 'tpa', 80); R['ft'] = rate('ftm_b', 'fta_b', 30)
    R['and1'] = rate('and1', 'fgm', 30)
    R['orbp'] = rate('orb', 'orb_opp', 60); R['drbp'] = rate('drb', 'drb_opp', 60)
    R['as2'] = rate('ast2', 'fgm2b', 30); R['as3'] = rate('ast3', 'tpm', 30)
    R['min10'] = agg.min10; R['minsd10'] = agg.minsd10; R['games'] = agg.games; R['pg'] = agg.pg; R['team'] = agg.team
    R['name'] = agg.name
    R['mpg'] = agg['min'] / agg.games
    return R, pri

def team_pace(date):
    """as-of possessions per 48 by team (EW), league average"""
    P = load()
    h = P[P.date < date].drop_duplicates(['gi', 'team_id'])
    dn = (pd.Timestamp(date) - pd.Timestamp('2020-01-01')).days
    w = 0.5 ** ((dn - h.dnum) / HL) * np.where(h.season == season_of(date), 1.0, SEASON_W)
    pace = h.tposs * 48 / h.gmin
    df = pd.DataFrame(dict(team=h.team, w=w, x=pace * w))
    g = df.groupby('team')[['w', 'x']].sum()
    lg = (pace * w).sum() / w.sum()
    return ((g.x + 10 * lg) / (g.w + 10)).to_dict(), lg
