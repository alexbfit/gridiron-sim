"""Run the play-by-play sim for a lab slate (SaberSim Milly lab pickle): as-of inputs, calibration to lines + target means."""
import numpy as np, pandas as pd, pickle, time, datetime as dt
import models as m, engine as E, info
from asof import AsOf, nk
GAMES = pd.read_csv('/root/nfl/games.csv')
PL = pd.read_csv('/root/nfl/players.csv', usecols=['gsis_id', 'display_name', 'position', 'latest_team'], low_memory=False).dropna(subset=['gsis_id'])
NAMEIX = {}
for g, n, p in zip(PL.gsis_id, PL.display_name, PL.position): NAMEIX.setdefault(nk(n), []).append(g)
ALIAS = {'LA': 'LAR', 'JAC': 'JAX', 'WSH': 'WAS', 'OAK': 'LV', 'SD': 'LAC', 'STL': 'LA'}
def tm(x): return {'LAR': 'LA', 'JAC': 'JAX', 'WSH': 'WAS'}.get(x, x)
OTHER = {'WR': (.022, 0.0), 'TE': (.010, 0.0), 'RB': (.010, .03)}
_D = None
def plays():
    global _D
    if _D is None: _D = m.load_plays()
    return _D
_LG = {}
def league(S):
    if S not in _LG: _LG[S] = pickle.load(open(f'/root/nfl/league_{S}.pkl', 'rb'))
    return _LG[S]

def slate_games(lab):
    d = lab['date']; gm = GAMES[(GAMES.gameday == d) & (GAMES.game_type == 'REG')]
    out = []
    for gk in sorted({p['game'] for p in lab['P'].values()}):
        a, b = [tm(x) for x in gk.split('_')]
        r = gm[((gm.home_team == a) & (gm.away_team == b)) | ((gm.home_team == b) & (gm.away_team == a))]
        if len(r): out.append(r.iloc[0])
    return out

PEN = ({}, {}, {})
INFO = {}
USE_INFO = False
import os as _os
NO_SNAP = bool(_os.environ.get('NO_SNAP'))
BENEF = float(_os.environ.get('BENEF', 0))
LIVEU = bool(_os.environ.get('LIVEU')); LIVE_U = {}
def build_team(ao, team, coach, labP, target):
    usage, qbs = ao.players(team)
    T = ao.team(team, coach)
    mine = [(i, p) for i, p in labP.items() if tm(p['team']) == team and p['pos'] in ('QB', 'RB', 'WR', 'TE')]
    players = []; used = set()
    for i, p in mine:
        cands = [g for g in NAMEIX.get(nk(p['name']), [])]
        g = next((c for c in cands if c in usage or c in qbs), cands[0] if cands else None)
        u = usage.get(g, {}) if g else {}
        pr = {'id': i, 'gsis': g, 'pos': p['pos'], 'name': p['name'], 'tgt': u.get('tgt', 0.0), 'car': u.get('car', 0.0), 'rzm': u.get('rzm', 1), 'glm': u.get('glm', 1),
              'cr_d': u.get('cr_d', 0), 'ypr': u.get('ypr', 1), 'ypc': u.get('ypc', 1), 'target': target.get(i, p['proj'])}
        if p['pos'] != 'QB' and pr['tgt'] + pr['car'] < 0.005 and p.get('proj') == 1 and USE_INFO:   # depth-chart-only player (full-week mode)
            rk = INFO.get(g, {}).get('depth', 3) if g else 3
            pr['tgt'] = {'WR': [.17, .14, .10, .04, .02], 'TE': [.12, .04, .02], 'RB': [.06, .04, .02, .01]}.get(p['pos'], [.02])[min(rk, 5) - 1 if p['pos'] == 'WR' else min(rk - 1, 2 if p['pos'] == 'TE' else 3)]
            pr['car'] = [.45, .20, .06, .02][min(rk - 1, 3)] if p['pos'] == 'RB' else 0.0
        elif p['pos'] != 'QB' and pr['tgt'] + pr['car'] < 0.005:      # no usage history (rookie / new arrival): seed from the projection
            pr['tgt'] = max(0.01, pr['target'] / 60 * (0.6 if p['pos'] == 'RB' else 1.0)); pr['car'] = max(0.0, pr['target'] / 40) if p['pos'] == 'RB' else 0.0
        if LIVEU and g in LIVE_U and p['pos'] != 'QB':      # the live sim's own usage shares (already depth/snap/bench adjusted)
            pr['tgt'], pr['car'] = LIVE_U[g]; pr['live_u'] = True
        players.append(pr); used.add(g)
    if USE_INFO and INFO:
        teams_d = INFO.get('_teams_with_depth', set())
        for pr in players:
            inf = INFO.get(pr.get('gsis'), {})
            pr['p_active'] = inf.get('p_active', 1.0)
            if 'depth' in inf and team in teams_d and not pr.get('live_u'):
                mlt = info.DEPTH_MULT.get(inf['dpos'], {}).get(inf['depth'], 0.3)
                pr['tgt'] *= mlt; pr['car'] *= mlt; pr['depth'] = inf['depth']
            if pr['pos'] == 'TE' and 'snap_mult' in inf and not NO_SNAP:
                pr['tgt'] *= inf['snap_mult']; pr['car'] *= inf['snap_mult']
    if USE_INFO and INFO and BENEF > 0:
        # vacated usage: a player ruled Out hands BENEF of his targets / carries to the next man up at his position (depth chart)
        for pr in players:
            if pr.get('p_active', 1.0) > 0 or pr['pos'] == 'QB': continue
            mates = [q for q in players if q is not pr and q['pos'] == pr['pos'] and q.get('p_active', 1.0) > 0]
            if not mates: continue
            nxt = min(mates, key=lambda q: (q.get('depth', 9), -(q['tgt'] + q['car'])))
            nxt['tgt'] += BENEF * pr['tgt']; nxt['car'] += BENEF * pr['car']; pr['tgt'] *= (1 - BENEF); pr['car'] *= (1 - BENEF)
    qb_l = [p for p in players if p['pos'] == 'QB']
    if USE_INFO and INFO:
        act_q = [p for p in qb_l if p.get('p_active', 1) > 0]
        qb = (min(act_q, key=lambda p: (p.get('depth', 9), -p['target'])) if any('depth' in p for p in act_q) else max(act_q, key=lambda p: p['target'])) if act_q else None
    else:
        qb = max(qb_l, key=lambda p: p['target']) if qb_l else None
    for p in players:
        if p['pos'] == 'QB': p['tgt'] = 0.0; p['car'] = 0.0 if p is not qb else p['car']
    if qb is None:
        qb = {'id': f'QB_{team}', 'pos': 'QB', 'name': 'QB', 'tgt': 0, 'car': .05, 'target': 15}; players.append(qb)
    rest = [p for p in qb_l if p is not qb]
    qb2 = max(rest, key=lambda p: p['target']) if rest else {'id': f'QB2_{team}', 'pos': 'QB', 'name': 'QB2', 'tgt': 0, 'car': 0, 'other': True}
    if qb2 not in players: players.append(qb2)
    q2 = qbs.get(qb2.get('gsis'), {})
    qb2.update({'sack_m': q2.get('sack_m', 1.15), 'scr_m': q2.get('scr_m', 1.0), 'int_m': q2.get('int_m', 1.25), 'cr_d': q2.get('cr_d', -0.15), 'ypr': q2.get('ypr', 0.92), 'car': 0.0})
    q = qbs.get(qb.get('gsis'), {})
    qb.update({'sack_m': q.get('sack_m', 1.0), 'scr_m': q.get('scr_m', 1.0), 'int_m': q.get('int_m', 1.0), 'cr_d': q.get('cr_d', 0.0), 'ypr': q.get('ypr', 1.0),
               'car': q.get('car', qb.get('car', 0.05)) or 0.04, 'ypc': q.get('ypc', 1.0), 'glm': q.get('glm', 1.0)})
    # renormalise usage over the active (slate) players + an "other" bucket per position
    st = sum(p['tgt'] for p in players); sc = sum(p['car'] for p in players)
    ot, oc = sum(v[0] for v in OTHER.values()), sum(v[1] for v in OTHER.values())
    for p in players:
        p['tgt'] = p['tgt'] / st * (1 - ot) if st else p['tgt']; p['car'] = p['car'] / sc * (1 - oc) if sc else p['car']
    for pos, (a, b) in OTHER.items():
        players.append({'id': f'OTH_{pos}_{team}', 'pos': pos, 'name': 'other', 'tgt': a, 'car': b, 'other': True})
    T.update({'players': players, 'qb': qb, 'qb2': qb2, 'theta': 0.0, 'team': team, 'pen_off': PEN[0].get(team, 1.0), 'pen_def': PEN[1].get(team, 1.0)})
    return T

def run_slate(lab, target, N=10000, iters=4, pilot=2000, seed=7, shocks=(0.12, 0.10, 0.06), share_cv=0.25, anchor=True, anchor_players=True, verbose=False):
    """target: lab player id -> mean to anchor. Returns {id: (N,) DK draws}, diagnostics."""
    S = int(lab['date'][:4]); gms = slate_games(lab); W = int(gms[0].week)
    d = plays(); M = league(S); ao = AsOf(d, M, S, W); L = E.League(ao.M)
    global PEN, INFO
    PEN = m.rates_asof(d, S, W)
    INFO = info.week_info(S, W, gms[0].gameday) if USE_INFO else {}
    global LIVE_U
    if LIVEU:
        import liveu; LIVE_U = liveu.live_usage(S, W, str(gms[0].gameday))
    rng = np.random.default_rng(seed); X, diag = {}, {}
    for g in gms:
        t0 = time.time(); h, a = g.home_team, g.away_team
        imp = {h: (g.total_line + g.spread_line) / 2, a: (g.total_line - g.spread_line) / 2}
        wind = float(g.wind) if (str(g.roof) in ('outdoors', 'open') and g.wind == g.wind) else 0.0
        crew = PEN[2].get(g.referee, 1.0)
        H = build_team(ao, h, g.home_coach, lab['P'], target); A = build_team(ao, a, g.away_coach, lab['P'], target)
        for it in range(iters if anchor else 1):
            out = E.simulate_game(L, H, A, pilot, rng, shocks, share_cv, wind=wind, crew=crew); pts, dst, k = E.dk_points(out)
            if not anchor: break
            for ti, T in enumerate((H, A)):
                sm = out['score'][:, ti].mean(); T['theta'] += np.log(imp[T['team']] / max(sm, 3)) / 1.4
            for T in (H, A) if anchor_players else ():
                for p in T['players']:
                    if p.get('other') or p['pos'] == 'QB': continue
                    mu = pts[:, out['ids'].index(p['id'])].mean(); r = np.clip(p['target'] / max(mu, .3), .6, 1.7) ** .9
                    p['tgt'] *= r; p['car'] *= r
        out = E.simulate_game(L, H, A, N, rng, shocks, share_cv, wind=wind, crew=crew); pts, dst, k = E.dk_points(out)
        for ti, T in enumerate((H, A)):
            for p in T['players']:
                if p.get('other'): continue
                X[p['id']] = pts[:, out['ids'].index(p['id'])]
            di = next((i for i, p in lab['P'].items() if p['pos'] == 'DST' and tm(p['team']) == T['team']), None)
            if di is not None: X[di] = dst[:, ti]
            X[f'K_{T["team"]}'] = k[:, ti]
        diag[(h, a)] = {'imp': imp, 'score_mean': out['score'].mean(0), 'score_sd': out['score'].std(0), 'margin_sd': (out['score'][:, 0] - out['score'][:, 1]).std(),
                        'total_sd': out['score'].sum(1).std(), 'corr': np.corrcoef(out['score'].T)[0, 1], 'plays': out['plays'].mean(0), 'pens': out['pens'].mean(0), 'theta': (H['theta'], A['theta']), 'secs': time.time() - t0}
        if verbose: print(h, a, {k: (np.round(v, 2) if not isinstance(v, dict) else v) for k, v in diag[(h, a)].items()}, flush=True)
    return X, diag
