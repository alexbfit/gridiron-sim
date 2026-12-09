"""Pre-game player info as of (S, W): official injury report status / practice, latest depth chart before the game, recent
snap-share trend. All from nflverse releases; nothing from the game itself or later."""
import pandas as pd, numpy as np, functools
DEPTH_MULT = {"QB": {1: 1.0, 2: 0.2, 3: 0.1}, "RB": {1: 1.0, 2: 1.0, 3: 0.8, 4: 0.6}, "WR": {1: 1.0, 2: 1.0, 3: 1.0, 4: 0.8, 5: 0.6}, "TE": {1: 1.0, 2: 1.0, 3: 1.0}}
PRACTICE = {"Full Participation in Practice": 1.0, "Limited Participation in Practice": 0.85, "Did Not Participate In Practice": 0.55}
ACTIVE = {"Out": 0.0, "Doubtful": 0.15, "Questionable": 0.9}
PL = pd.read_csv('/root/nfl/players.csv', usecols=['gsis_id', 'pfr_id'], low_memory=False).dropna()
PFR = dict(zip(PL.pfr_id, PL.gsis_id))
@functools.lru_cache(None)
def inj(y): return pd.read_csv(f'/root/nfl/inj_{y}.csv', low_memory=False)
@functools.lru_cache(None)
def snaps(y):
    s = pd.read_csv(f'/root/nfl/snaps_{y}.csv', low_memory=False); s['gsis'] = s.pfr_player_id.map(PFR); return s[s.game_type == 'REG']
@functools.lru_cache(None)
def depth(y): return pd.read_csv(f'/root/nfl/depth_{y}.csv', low_memory=False)
def week_info(S, W, gameday):
    out = {}
    r = inj(S); r = r[(r.week == W) & (r.game_type == 'REG')]
    for g, st, pr in zip(r.gsis_id, r.report_status, r.practice_status):
        p = ACTIVE.get(st, 1.0)
        if st == 'Questionable' and pr in PRACTICE: p = PRACTICE[pr]
        out.setdefault(g, {})['p_active'] = p
    d = depth(S)
    if 'dt' in d.columns:      # 2025+: timestamped snapshots; take the latest before game day
        d = d[d.dt < str(gameday)]; d = d[d.pos_abb.isin(['QB', 'RB', 'WR', 'TE'])]
        if len(d):
            last = d.groupby('team').dt.transform('max'); d = d[d.dt == last]
            for g, pos, rk, tm in zip(d.gsis_id, d.pos_abb, d.pos_rank, d.team):
                o = out.setdefault(g, {}); o['depth'] = min(o.get('depth', 99), int(rk)); o['dpos'] = pos
            out['_teams_with_depth'] = set(d.team)
    else:
        d = d[(d.week == W) & (d.formation == 'Offense') & d.position.isin(['QB', 'RB', 'WR', 'TE'])]
        for g, pos, rk in zip(d.gsis_id, d.position, d.depth_team):
            o = out.setdefault(g, {}); o['depth'] = min(o.get('depth', 99), int(rk)); o['dpos'] = pos
        out['_teams_with_depth'] = set(d.club_code)
    s = pd.concat([snaps(S - 1), snaps(S)]); s = s[(s.season < S) | (s.week < W)]
    for g, grp in s.groupby('gsis'):
        grp = grp.sort_values(['season', 'week'], ascending=False).head(20); sp = grp.offense_pct.values
        if len(sp) >= 3:
            w = 0.9 ** np.arange(len(sp)); recent = (sp[:2] * np.array([.6, .4][:len(sp[:2])])).sum() / np.array([.6, .4][:len(sp[:2])]).sum()
            out.setdefault(g, {})['snap_mult'] = float(np.clip((recent + .05) / ((sp * w).sum() / w.sum() + .05), .5, 1.6))
    return out

def depth_team(S, W, gameday):
    d = depth(S)
    if 'dt' in d.columns:
        d = d[d.dt < str(gameday)]
        if not len(d): return {}
        d = d[d.dt == d.groupby('team').dt.transform('max')]; return dict(zip(d.gsis_id, d.team))
    d = d[(d.week == W) & (d.formation == 'Offense')]; return dict(zip(d.gsis_id, d.club_code))
