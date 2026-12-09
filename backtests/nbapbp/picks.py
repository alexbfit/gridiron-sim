"""Live NBA builder (nba_daily settings) on SaberSim slates with either the current sim (box: sim.py copula on SS
quantiles) or the possession sim (pbp: anch<seed> draws, re-centred to the SS projection so means match exactly).
usage: picks.py --arm pbp|box --seed 1 --out res.pkl [--workers 3]"""
import os, sys, pickle, time, argparse
sys.path.insert(0, os.path.expanduser('~/nbascripts'))
import numpy as np
import nbalib as N
ap = argparse.ArgumentParser()
ap.add_argument('--arm', required=True); ap.add_argument('--seed', type=int, default=1); ap.add_argument('--out', required=True)
ap.add_argument('--workers', type=int, default=3); ap.add_argument('--n', type=int, default=20)
a = ap.parse_args()
SIMS = os.path.expanduser('~/nbapbp/sims')

def settings(ng):
    if 0 < ng <= 4: return 'mean', 1.0
    return 'p98', 0.35

def draws_for(s, ps, i):
    if a.arm == 'box':
        ps2, dr = N.sim_matrix({'sport': 'NBA', 'players': ps}, 5000, seed=a.seed * 1000 + i, players=ps)
        return dr
    z = np.load(f"{SIMS}/{s['slate_id']}.npz")
    assert list(z['si']) == [p['si'] for p in ps]
    key = 'anch%d' % a.seed if a.arm == 'pbp' else a.arm
    dr = z[key].astype(np.float32)
    if a.arm.startswith('raw'):
        return dr
    mu = np.array([p['proj'] for p in ps], np.float32)
    return dr + (mu - dr.mean(1))[:, None]

def one(i):
    s = N.slates()[i]
    ps = N.engine_players(s)
    if len(ps) < 16: return None
    if a.arm != 'box' and not os.path.exists(f"{SIMS}/{s['slate_id']}.npz"): return None
    dr = draws_for(s, ps, i)
    rank, mx = settings(s['num_games'])
    o = N.O.Opts(n=a.n, stacks=[3], max_exp=mx, min_uniq=3, rank=rank, candidates=4, seed=a.seed)
    t = time.time()
    try:
        cands = N.O.candidates({'sport': 'NBA', 'date': s['date']}, ps, dr, o)
        ch = N.O.select({'sport': 'NBA', 'date': s['date']}, ps, dr, cands, o)
    except Exception as e:
        return (s['slate_id'], None, None, repr(e))
    si = lambda L: [ps[k]['si'] for k in L]
    strip = lambda c: {k: v for k, v in c.items() if k != 'idx'} | {'si': si(c['idx'])}
    return (s['slate_id'], [strip(c) for c in cands], [strip(c) for c in ch], time.time() - t)

if __name__ == '__main__':
    from multiprocessing import Pool
    idx = list(range(len(N.slates())))
    PART = a.out + '.part'
    res = pickle.load(open(PART, 'rb')) if os.path.exists(PART) else {}
    todo = [i for i in idx if N.slates()[i]['slate_id'] not in res]
    if a.arm != 'box':
        todo = [i for i in todo if os.path.exists(f"{SIMS}/{N.slates()[i]['slate_id']}.npz")]
    with Pool(a.workers) as p:
        for k, r in enumerate(p.imap_unordered(one, todo)):
            if r: res[r[0]] = r[1:]
            if k % 10 == 0: pickle.dump(res, open(PART, 'wb'))
    pickle.dump(res, open(PART, 'wb'))
    pickle.dump(res, open(a.out, 'wb'))
    print('done', len(res))
