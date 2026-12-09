"""Raw play-by-play means for every player who has recent usage, every game of a week (no props, no injury info)."""
import numpy as np, pandas as pd, pickle, sys, os, warnings
warnings.filterwarnings('ignore')
import slate, engine as E, models as m, info
from asof import AsOf
from multiprocessing import Pool
SUF = os.environ.get('SUF', '')
COVER = bool(os.environ.get('COVER'))
DTEAM = {}
slate.USE_INFO = bool(SUF)
NAME = dict(zip(slate.PL.gsis_id, slate.PL.display_name))
def week(arg):
    S, W = arg; fn = f'/root/arms/full{SUF}/{S}_{W}.csv'
    if os.path.exists(fn): return fn
    gms = slate.GAMES[(slate.GAMES.season == S) & (slate.GAMES.week == W) & (slate.GAMES.game_type == 'REG') & slate.GAMES.spread_line.notna()]
    d = slate.plays(); M = slate.league(S); ao = AsOf(d, M, S, W); L = E.League(ao.M); slate.PEN = m.rates_asof(d, S, W)
    if slate.USE_INFO:
        slate.INFO = info.week_info(S, W, gms.gameday.min())
        if slate.LIVEU:
            import liveu; slate.LIVE_U = liveu.live_usage(S, W, str(gms.gameday.min()))
        DTEAM.clear(); DTEAM.update(info.depth_team(S, W, gms.gameday.min()))
    rng = np.random.default_rng(S * 100 + W); rows = []
    recent = ao.h[(ao.h.season == S) | (ao.h.season == S - 1)]
    for _, g in gms.iterrows():
        P = {}
        for team, opp in ((g.home_team, g.away_team), (g.away_team, g.home_team)):
            usage, qbs = ao.players(team)
            tg = recent[recent.posteam == team]; keys = sorted({(a, b) for a, b in zip(tg.season, tg.week)}, reverse=True)[:4]
            last = tg[[k in set(keys) for k in zip(tg.season, tg.week)]]
            seen = set(last.receiver_player_id.dropna()) | set(last.rusher_player_id.dropna()) | set(last.passer_player_id.dropna())
            lastg = tg[[k == keys[0] for k in zip(tg.season, tg.week)]] if keys else tg.iloc[:0]
            qb1 = lastg.passer_player_id.value_counts().index[0] if len(lastg) and lastg.passer_player_id.notna().any() else None
            for pid, u in usage.items():
                if pid not in seen or u['pos'] not in ('RB', 'WR', 'TE', 'QB'): continue
                P[pid] = {'name': NAME.get(pid, pid), 'pos': u['pos'], 'team': team, 'opp': opp, 'proj': (20 if pid == qb1 else (1 if u['pos'] == 'QB' else 5)), 'game': 'x'}
            if slate.USE_INFO and COVER:
                # coverage: everyone on the latest pre-game depth chart, even with no recent usage (rookies, call-ups, backups)
                for g_, inf in slate.INFO.items():
                    if g_ == '_teams_with_depth' or not isinstance(inf, dict) or 'depth' not in inf or g_ in P: continue
                    if DTEAM.get(g_) != team: continue
                    P[g_] = {'name': NAME.get(g_, g_), 'pos': inf['dpos'], 'team': team, 'opp': opp, 'proj': 1, 'game': 'x'}
            if qb1 and qb1 not in P: P[qb1] = {'name': NAME.get(qb1, qb1), 'pos': 'QB', 'team': team, 'opp': opp, 'proj': 20, 'game': 'x'}
        # build_team matches lab players by name -> gsis; give it the gsis directly
        save = slate.NAMEIX
        try:
            slate.NAMEIX = {**save, **{slate.nk(p['name']): [i] for i, p in P.items()}}
            H = slate.build_team(ao, g.home_team, g.home_coach, P, {}); A = slate.build_team(ao, g.away_team, g.away_coach, P, {})
        finally: slate.NAMEIX = save
        imp = {g.home_team: (g.total_line + g.spread_line) / 2, g.away_team: (g.total_line - g.spread_line) / 2}
        wind = float(g.wind) if (str(g.roof) in ('outdoors', 'open') and g.wind == g.wind) else 0.0; crew = slate.PEN[2].get(g.referee, 1.0)
        for it in range(3):
            o = E.simulate_game(L, H, A, 1000, rng, (0.06, 0, 0), 0.25, wind=wind, crew=crew)
            for ti, T in enumerate((H, A)): T['theta'] += np.log(imp[T['team']] / max(o['score'][:, ti].mean(), 3)) / 1.4
        o = E.simulate_game(L, H, A, 4000, rng, (0.06, 0, 0), 0.25, wind=wind, crew=crew); pts, dst, k = E.dk_points(o)
        for T in (H, A):
            for p in T['players']:
                if p.get('other') or p['id'] not in P: continue
                x = pts[:, o['ids'].index(p['id'])]
                if p.get('p_active', 1.0) == 0: continue
                rows.append(dict(season=S, week=W, player_name=P[p['id']]['name'], gsis_id=p['id'], team=T['team'], pos=p['pos'], mean=round(float(x.mean()), 2), sd=round(float(x.std()), 2), qb1=bool(p is T['qb'])))
        for ti, T in enumerate((H, A)):
            rows.append(dict(season=S, week=W, player_name=f'{T["team"]} DST', gsis_id=f'DST_{T["team"]}', team=T['team'], pos='DST', mean=round(float(dst[:, ti].mean()), 2), sd=round(float(dst[:, ti].std()), 2), qb1=False))
    pd.DataFrame(rows).to_csv(fn, index=False); print(S, W, len(rows), flush=True); return fn
if __name__ == '__main__':
    os.makedirs(f'/root/arms/full{SUF}', exist_ok=True)
    jobs = [(2025, w) for w in range(1, 19)] + [(2026, w) for w in range(1, 14)]
    with Pool(4) as p: fs = list(p.imap_unordered(week, jobs))
    df = pd.concat([pd.read_csv(f) for f in sorted(fs)]).sort_values(['season', 'week', 'team', 'pos', 'mean'], ascending=[True, True, True, True, False])
    os.makedirs('/mnt/project-files/research/projections/', exist_ok=True)
    df.to_csv(f'/mnt/project-files/research/projections/pbp_raw_means{SUF}.csv', index=False); print('rows', len(df))
