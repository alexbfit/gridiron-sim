"""Run the possession sim on SaberSim slates. Per slate -> ~/nbapbp/sims/<slate_id>.npz with
  si [np] (index into s['players'], same order as nbalib.engine_players), raw [np, nraw] (no DK anchor), and for each seed
  anch<seed> [np, n] (DK means anchored to SS proj). Minutes anchored to SS minutes, team points to closing lines.
usage: runslate.py [--limit K] [--workers 4] [--seeds 1,2,3] [--n 5000] [--nraw 2000]"""
import os, sys, time, pickle, argparse
sys.path.insert(0, os.path.dirname(__file__))
import numpy as np, pandas as pd
O = os.path.expanduser('~/nbapbp'); OUT = f'{O}/sims'
KAPPA = 0.0035; MSD = 0.17; P_INJ = 0.01
GC = os.path.expanduser('~/nbapbp/gcache')

def slate_games(s, R):
    """SS slate -> {(home, away): [players]} using closing lines for home/away; players = engine players (proj>0, salary)."""
    import slate as SL
    sys.path.insert(0, os.path.expanduser('~/nbascripts')); import nbalib as N
    eps = N.engine_players(s)
    games = {}
    L = SL.lines()
    for k, p in enumerate(eps):
        key = (s['date'], frozenset((p['team'], p['opp'])))
        ln = L.get(key)
        if ln is None:
            # SS slate date is ET date; lines use ET date too, but try +-1 day
            for dd in (-1, 1):
                d2 = str((pd.Timestamp(s['date']) + pd.Timedelta(days=dd)).date())
                ln = L.get((d2, frozenset((p['team'], p['opp']))))
                if ln: break
        if ln is None:
            home, away, hs, tot = sorted([p['team'], p['opp']]) + [0.0, 226.0]
        else:
            home, away, hs, tot = ln
        sp = s['players'][p['si']]
        aid = SL.match(p['name'], p['team'], R)
        pg = 'G' if any(x in ('PG', 'SG') for x in sp['pos']) else ('C' if 'C' in sp['pos'] else 'F')
        if aid is not None and aid in R.index:
            pg = R.loc[aid, 'pg']
        tmin = sp.get('minutes') or max(4.0, p['proj'] * 0.75)
        games.setdefault((home, away, hs, tot, ln is not None), []).append(dict(k=k, si=p['si'], team=0 if p['team'] == home else 1, aid=aid,
                                                                          pg=pg, tmin=float(tmin), tdk=p['proj'], name=p['name']))
    return eps, games

def sim_game(s, pl, home, away, hs, tot, R, pri, pace, lg, seeds, n, nraw):
    import slate as SL, engine as E
    pl = [dict(p) for p in pl]
    for t in (0, 1):
        while sum(p['team'] == t for p in pl) < 6:
            pl.append(dict(k=-1, si=-1, team=t, aid=None, pg='F', tmin=8.0, tdk=None, name='ghost'))
    for t in (0, 1):     # SS minutes sum per team -> 240
        tot_m = sum(p['tmin'] for p in pl if p['team'] == t)
        for p in pl:
            if p['team'] == t: p['tmin'] *= 240.0 / max(tot_m, 1)
    tp = ((tot - hs) / 2, (tot + hs) / 2)
    inv = {v: k for k, v in SL.ESPN2DK.items()}
    pc = pace.get(inv.get(home, home), lg) * pace.get(inv.get(away, away), lg) / lg
    g = SL.build_game(pl, tp, pc, R, pri, msd=MSD, p_inj=P_INJ)
    g['kappa'] = KAPPA
    import zlib; seed0 = zlib.crc32(f"{s['date']}{home}{away}".encode())
    rng = np.random.default_rng(seed0)
    SL.calibrate(g, rng, mode='raw', iters=3, n=1000)
    real = np.array([p['k'] >= 0 for p in pl])
    o = E.simulate(g, nraw, rng)
    out = dict(pids=np.array([s['players'][p['si']]['pid'] for p in pl if p['k'] >= 0]), raw=E.dk_points(o)[:, real].T.astype(np.float16),
               rawmin=o['min'].mean(0)[real].astype(np.float32), rawscore=o['score'].mean(0))
    SL.calibrate(g, rng, mode='anch', iters=3, n=1000)
    for sd in seeds:
        o = E.simulate(g, n, np.random.default_rng(sd * 100003 + seed0))
        out[f'anch{sd}'] = E.dk_points(o)[:, real].T.astype(np.float16)
    out['theta'] = g['theta']; out['alpha'] = g['alpha'][real]; out['score_sd'] = o['score'].std(0)
    return out

def run_slate(i, seeds=(1, 2, 3), n=5000, nraw=2000, force=False):
    import asof as A
    sys.path.insert(0, os.path.expanduser('~/nbascripts')); import nbalib as N
    s = N.slates()[i]
    fn = f'{OUT}/{s["slate_id"]}.npz'
    if os.path.exists(fn) and not force: return s['slate_id'], 'cached', 0
    t0 = time.time()
    R, pri = A.asof(s['date']); pace, lg = A.team_pace(s['date'])
    eps, games = slate_games(s, R)
    npl = len(eps)
    raw = np.zeros((npl, nraw), np.float16)
    anch = {sd: np.zeros((npl, n), np.float16) for sd in seeds}
    rawmin = np.zeros(npl, np.float32); info = []
    os.makedirs(GC, exist_ok=True)
    for (home, away, hs, tot, has_line), pl in games.items():
        pids = sorted(s['players'][p['si']]['pid'] for p in pl)
        gfn = f"{GC}/{s['date']}_{home}_{away}.npz"
        z = None
        if os.path.exists(gfn):
            z = np.load(gfn, allow_pickle=True)
            if set(pids) - set(z['pids'].tolist()): z = None
        if z is None:
            z = sim_game(s, pl, home, away, hs, tot, R, pri, pace, lg, seeds, n, nraw)
            np.savez(gfn + '.tmp.npz', **z); os.replace(gfn + '.tmp.npz', gfn)
            z = np.load(gfn, allow_pickle=True)
        pos = {pid: j for j, pid in enumerate(z['pids'].tolist())}
        for p in pl:
            if p['k'] < 0: continue
            j = pos[s['players'][p['si']]['pid']]
            raw[p['k']] = z['raw'][j]; rawmin[p['k']] = z['rawmin'][j]
            for sd in seeds: anch[sd][p['k']] = z[f'anch{sd}'][j]
        info.append(dict(home=home, away=away, hs=hs, tot=tot, has_line=has_line, theta=z['theta'].tolist()))
    os.makedirs(OUT, exist_ok=True)
    np.savez(fn + '.tmp.npz', si=np.array([p['si'] for p in eps]), raw=raw, rawmin=rawmin,
             **{f'anch{sd}': a for sd, a in anch.items()}, info=np.array(repr(info)))
    os.replace(fn + '.tmp.npz', fn)
    return s['slate_id'], len(games), time.time() - t0

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--limit', type=int, default=0); ap.add_argument('--workers', type=int, default=4)
    ap.add_argument('--only', default='')
    a = ap.parse_args()
    sys.path.insert(0, os.path.expanduser('~/nbascripts')); import nbalib as N
    S = N.slates()
    idx = list(range(len(S)))
    if a.only: idx = [int(x) for x in a.only.split(',')]
    if a.limit: idx = idx[:a.limit]
    from multiprocessing import Pool
    t = time.time()
    with Pool(a.workers) as p:
        for k, r in enumerate(p.imap_unordered(run_slate, idx)):
            print(k, r, round(time.time() - t), flush=True)
