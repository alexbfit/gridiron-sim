"""SaberSim slate -> per-game engine inputs (ESPN as-of rates, rotation tables, closing lines) -> anchored 10k sims ->
DK draws matrix aligned with nbalib.engine_players(s).
Anchors: team points to the closing spread/total (theta), player minutes to the target (SS minutes), and (mode 'anch')
player DK means to the target projection (activity multiplier). Mode 'raw' leaves player DK means to the engine."""
import os, sys, re, unicodedata, time
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
import asof as A, engine as E
O = os.path.expanduser('~/nbapbp')
TB = np.load(f'{O}/tables.npz')
ESPN2DK = {'GS': 'GSW', 'NY': 'NYK', 'NO': 'NOP', 'SA': 'SAS', 'UTAH': 'UTA', 'WSH': 'WAS'}
LINES = os.path.expanduser('~/nbapbp/lines')

def dk(t): return ESPN2DK.get(t, t)

def norm(s):
    s = unicodedata.normalize('NFKD', str(s)).encode('ascii', 'ignore').decode().lower()
    s = re.sub(r'\b(jr|sr|ii|iii|iv)\b', '', s)
    return re.sub(r'[^a-z]', '', s)

_lines = None
def lines():
    global _lines
    if _lines is None:
        fs = [f for f in os.listdir(LINES) if f.endswith('.csv')]
        L = pd.concat([pd.read_csv(f'{LINES}/{f}', usecols=['date', 'away_team', 'home_team', 'home_spread', 'total']) for f in fs])
        L['home_team'] = L.home_team.map(dk); L['away_team'] = L.away_team.map(dk)
        _lines = {}
        for r in L.itertuples():
            _lines[(r.date, frozenset((r.home_team, r.away_team)))] = (r.home_team, r.away_team, r.home_spread, r.total)
    return _lines

_names = None
def name_index():
    global _names
    if _names is None:
        P = A.load()
        x = P.sort_values('date').groupby('athlete_id').agg(name=('name', 'last'), team=('team', 'last'))
        _names = {}
        for aid, r in x.iterrows():
            _names.setdefault(norm(r['name']), []).append(aid)
    return _names

def match(name, team, R):
    ids = name_index().get(norm(name), [])
    if not ids:
        nm = norm(name)
        ids = [a for k, v in name_index().items() if len(k) > 5 and (k.startswith(nm[:6]) and k.endswith(nm[-5:])) for a in v]
    if len(ids) > 1:
        ids2 = [a for a in ids if a in R.index and dk(R.loc[a, 'team']) == team]
        ids = ids2 or ids
    return ids[0] if ids else None

def player_params(R, pri, aid, pg):
    """engine parameters for one player (prior row if no history)"""
    if aid is not None and aid in R.index:
        r = R.loc[aid]
    else:
        p = pri.loc[pg]
        r = dict(fga2=p.fga2 / p.pon, tpa=p.tpa / p.pon, sh2=p.sh2 / p.pon, sh3=p.sh3 / p.pon, bon=p.bon / p.pon, tov=p.tov / p.pon,
                 ast=p.ast / p.pon, stl=p.stl / p.pon, blk=p.blk / p.pon, pf_sh=p.pf_sh / p.pon, pf_nsh=p.pf_nsh / p.pon,
                 fg2=p.fgm2b / p.fga2, fg3=p.tpm / p.tpa, ft=p.ftm_b / p.fta_b, and1=p.and1 / p.fgm, orbp=p.orb / p.orb_opp,
                 drbp=p.drb / p.drb_opp, as2=p.ast2 / p.fgm2b, as3=p.ast3 / p.tpm)
    u = r['fga2'] + r['tpa'] + r['sh2'] + r['sh3'] + r['tov']
    sh = r['fga2'] + r['tpa'] + r['sh2'] + r['sh3']
    return dict(u=u, ptov=r['tov'] / u, p3=(r['tpa'] + r['sh3']) / sh, qsh2=r['sh2'] / (r['fga2'] + r['sh2']),
                qsh3=r['sh3'] / max(r['tpa'] + r['sh3'], 1e-6), fg2=r['fg2'], fg3=r['fg3'], ft=r['ft'], and1=r['and1'],
                as2=min(r['as2'], .95), as3=min(r['as3'], .99), w_ast=r['ast'], w_stl=r['stl'], w_blk=r['blk'], w_orb=r['orbp'],
                w_drb=r['drbp'], w_pfsh=r['pf_sh'], w_pfnsh=r['pf_nsh'], w_bon=r['bon'])

KEYS = ['u', 'ptov', 'p3', 'qsh2', 'qsh3', 'fg2', 'fg3', 'ft', 'and1', 'as2', 'as3', 'w_ast', 'w_stl', 'w_blk', 'w_orb', 'w_drb',
        'w_pfsh', 'w_pfnsh', 'w_bon']

def build_game(players, tpts, pace, R, pri, msd=0.15, p_inj=0.01, p_out_scale=1.0):
    """players: list of dict(team 0/1, aid, pg, tmin, tdk). tpts: (team0 pts, team1 pts)."""
    g = {k: np.array([player_params(R, pri, p['aid'], p['pg'])[k] for p in players], np.float64) for k in KEYS}
    T = np.array([p['team'] for p in players]); g['team'] = T
    tmin = np.array([p['tmin'] for p in players], float)
    rank = np.zeros(len(T), int)
    for t in (0, 1):
        ix = np.where(T == t)[0]
        o = ix[np.argsort(-tmin[ix], kind='stable')]
        rank[o] = np.arange(1, len(o) + 1)
    g['rank'] = rank
    g['base'] = TB['base']; g['G'] = TB['G']; F = TB['F'].copy(); F[:, :, 6] = 0; g['F'] = F; g['MB'] = TB['MB']
    rkm = TB['base'].sum(1)[np.minimum(rank, 13) - 1]
    g['mscale'] = np.clip(tmin / np.maximum(rkm, 0.5), 0, 20)
    g['msd'] = np.interp(tmin, [5, 12, 20, 28, 36], [0.55, 0.35, 0.22, 0.15, 0.08]) * (msd / 0.15)
    g['p_inj'] = p_inj; g['udrift'] = 0.25; g['kappa'] = 0.0035
    lg_stl = (pri.stl.sum() / pri.pon.sum()); lg_blk = pri.blk.sum() / pri.pon.sum()
    g['stl_ref'] = 5 * lg_stl; g['blk_ref'] = 5 * lg_blk
    lg_nsf = pri.pf_nsh.sum() / pri.pon.sum()
    g['nsf'] = np.array([5 * lg_nsf, 5 * lg_nsf])
    g['mu'] = 2880.0 / (2 * pace) * 0.93
    g['theta'] = np.ones(2)
    g['tpts'] = np.array(tpts, float); g['pace'] = pace
    g['tmin'] = tmin; g['tdk'] = np.array([p.get('tdk') or np.nan for p in players], float)
    g['alpha'] = np.ones(len(T))
    g['p_out'] = np.select([tmin < 12, tmin < 20], [0.30, 0.05], 0.017) * p_out_scale
    g['u0'] = g['u'].copy(); g['wa0'] = g['w_ast'].copy(); g['wo0'] = g['w_orb'].copy(); g['wd0'] = g['w_drb'].copy()
    g['ws0'] = g['w_stl'].copy(); g['wb0'] = g['w_blk'].copy()
    return g

def apply_alpha(g):
    a = g['alpha']
    g['u'] = g['u0'] * a; g['w_ast'] = g['wa0'] * a; g['w_orb'] = g['wo0'] * a; g['w_drb'] = g['wd0'] * a
    g['w_stl'] = g['ws0'] * a; g['w_blk'] = g['wb0'] * a

def calibrate(g, rng, mode='anch', iters=4, n=1500, log=None):
    for it in range(iters):
        o = E.simulate(g, n, rng)
        mins = o['min'].mean(0); pts = o['score'].mean(0); poss = o['poss'].mean()
        dkm = E.dk_points(o).mean(0)
        ok = g['tmin'] > 0
        g['mscale'] = np.where(ok, g['mscale'] * (g['tmin'] / np.maximum(mins, 0.3)) ** 0.9, 0)
        g['theta'] = g['theta'] * (g['tpts'] / np.maximum(pts, 50)) ** 0.8
        g['mu'] = g['mu'] * (poss * 48 / (48 + 5 * (o['nper'].mean() - 4))) / g['pace']
        if mode == 'anch':
            has = ~np.isnan(g['tdk']) & ok
            # remove the minutes error from the DK ratio so alpha only fixes per-minute production
            ratio = g['tdk'] / np.maximum(dkm, 0.5) * np.maximum(mins, 0.3) / np.maximum(g['tmin'], 0.3)
            g['alpha'] = np.where(has, g['alpha'] * np.clip(ratio, 0.5, 2.0) ** 0.8, g['alpha'])
            g['alpha'] = np.clip(g['alpha'], 0.25, 4)
            apply_alpha(g)
        if log:
            err = np.abs(mins - g['tmin'])[ok].mean()
            derr = np.nanmean(np.abs(dkm - g['tdk'])[ok]) if mode == 'anch' else np.nan
            log(f'  it{it} poss {poss:.1f}/{g["pace"]:.1f} pts {pts.round(1)}/{g["tpts"]} minerr {err:.2f} dkerr {derr:.2f}')
    return g
