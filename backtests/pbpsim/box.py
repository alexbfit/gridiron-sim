"""The live box-score sim (jobs/simulate.py, unchanged code) fed the same as-of nflverse inputs as the play-by-play sim."""
import sys, numpy as np, pandas as pd
sys.path.insert(0, '/home/user/gridiron-sim/jobs')
import simulate as LIVE
import slate as SL
from asof import nk
ST = {}
def stats(y):
    if y not in ST: ST[y] = pd.read_csv(f'/root/nfl/stats_{y}.csv.gz', low_memory=False)
    return ST[y]
def ctx_asof(S, W, games_rows):
    st = pd.concat([stats(S - 1), stats(S)]); st = st[(st.season_type == 'REG') & ((st.season < S) | (st.week < W))]
    st = st.rename(columns={'passing_interceptions': 'interceptions'})
    for c in ('targets', 'receptions', 'receiving_yards', 'receiving_tds', 'carries', 'rushing_yards', 'rushing_tds', 'attempts', 'passing_yards', 'passing_tds', 'interceptions', 'sacks_suffered'):
        st[c] = st[c].fillna(0)
    st['team'] = st.team.replace({'LA': 'LA'})
    logs = st[['player_id', 'season', 'week', 'team', 'position', 'targets', 'receptions', 'receiving_yards', 'receiving_tds', 'carries', 'rushing_yards', 'rushing_tds', 'attempts', 'passing_yards', 'passing_tds', 'interceptions']].to_dict('records')
    tm = st.groupby(['team', 'season', 'week']).agg(attempts=('attempts', 'sum'), carries=('carries', 'sum'), sacks=('sacks_suffered', 'sum'), targets=('targets', 'sum'),
                                                   passing_tds=('passing_tds', 'sum'), rushing_tds=('rushing_tds', 'sum'), interceptions=('interceptions', 'sum')).reset_index().to_dict('records')
    games = [dict(game_id=g.game_id, season=int(g.season), week=int(g.week), home_team=g.home_team, away_team=g.away_team, spread_line=float(g.spread_line), total_line=float(g.total_line),
                  roof=g.roof, wind=(float(g.wind) if g.wind == g.wind else None), temp=(float(g.temp) if g.temp == g.temp else None)) for g in games_rows]
    return {'games': games, 'dvp': [], 'team': tm, 'logs': logs, 'snaps': {}, 'injuries': {}, 'weather': {}, 'depth': {}}

def run_box(lab, seed=7, N=10000):
    S = int(lab['date'][:4]); gms = SL.slate_games(lab); W = int(gms[0].week)
    ctx = ctx_asof(S, W, gms)
    known = {(nk(r['player_id']),) for r in []}
    sal = []
    ids_by_team = {}
    for r in ctx['logs']: ids_by_team.setdefault(r['team'], set()).add(r['player_id'])
    for i, p in lab['P'].items():
        team = SL.tm(p['team']); opp = SL.tm(p['opp'])
        if p['pos'] == 'DST': pid = None
        else:
            c = SL.NAMEIX.get(nk(p['name']), []); pid = next((x for x in c if x in ids_by_team.get(team, ())), c[0] if c else None)
        sal.append({'site_player_id': i, 'player_id': pid, 'team': team, 'opponent': opp, 'position': p['pos'], 'status': '', 'salary': int(p['salary']), 'player_name': p['name']})
    sl = {'season': S, 'week': W, 'site': 'DK', 'game_ids': [g.game_id for g in gms], 'slate_key': f'lab_{lab["cid"]}'}
    sc, dk, fd = LIVE.simulate(sl, sal, ctx, N, seed=seed)
    return {k: np.asarray(v) for k, v in dk.items()}
