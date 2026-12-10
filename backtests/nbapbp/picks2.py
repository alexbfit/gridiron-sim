"""Live NBA builder replay (nba_daily settings: stack 3, 80 candidate solves cycling upside (0,.35,.7,1) on p85,
min-uniq 3; select by p98 with .35 cap, or by mean with no cap on <= 4-game slates) with fast HiGHS solves.
Arm 'box': draws = jobs/sports/sim.py copula on SS quantiles (seed), p85 = SS q85.
Arm 'pbp': draws = possession-sim anch<seed> re-centred to SS proj; p85 = the draws' own 85th percentile.
Optional --bonus K: add K to the ranking stat of lineups holding a team's top-2 projected players (builder-track idea).
usage: picks2.py --arm pbp --seed 1 --out ~/nbapbp/res/pbp_s1.pkl"""
import os, sys, pickle, time, argparse
sys.path.insert(0, os.path.expanduser('~/nbascripts'))
import numpy as np
import nbalib as N
from fastgen import Gen
from sports.optimize import prune, RULES, Opts, select, _stats
ap = argparse.ArgumentParser()
ap.add_argument('--arm', required=True); ap.add_argument('--seeds', default='1,2,3'); ap.add_argument('--out', required=True)
ap.add_argument('--workers', type=int, default=4); ap.add_argument('--n', type=int, default=20)
a = ap.parse_args()
SEEDS = [int(x) for x in a.seeds.split(',')]
SIMS = os.path.expanduser('~/nbapbp/sims')
UPS = (0.0, 0.35, 0.7, 1.0)

def draws_for(s, ps, i, seed):
    if a.arm == 'box':
        _, dr = N.sim_matrix({'sport': 'NBA', 'players': ps}, 5000, seed=seed * 1000 + i, players=ps)
        return dr, np.array([max(p['q'][85], p['proj']) for p in ps])
    z = np.load(f"{SIMS}/{s['slate_id']}.npz")
    assert list(z['si']) == [p['si'] for p in ps]
    mu = np.array([p['proj'] for p in ps], np.float32)
    dr = z['anch%d' % seed].astype(np.float32)
    dr = dr + (mu - dr.mean(1))[:, None]
    if a.arm == 'pbpshuf':      # same marginals, no correlation: permute each player's draws independently
        rr = np.random.default_rng(seed * 7 + i)
        dr = np.take_along_axis(dr, rr.random(dr.shape).argsort(1), 1)
    allz = np.concatenate([z['anch%d' % sd].astype(np.float32) for sd in (1, 2, 3)], 1)
    allz = allz + (mu - allz.mean(1))[:, None]
    return dr, np.maximum(np.quantile(allz, 0.85, axis=1), mu)

def one(i):
    s = N.slates()[i]
    ps = N.engine_players(s)
    if len(ps) < 16: return None
    if a.arm != 'box' and not os.path.exists(f"{SIMS}/{s['slate_id']}.npz"): return None
    t = time.time()
    dr, p85 = draws_for(s, ps, i, SEEDS[0])
    mean = np.array([p['proj'] for p in ps])
    small = 0 < s['num_games'] <= 4
    o = Opts(n=a.n, stacks=[3], max_exp=1.0 if small else 0.35, min_uniq=3, rank='mean' if small else 'p98', candidates=4, seed=1)
    pool = prune(ps, mean + 0.5 * (p85 - mean), RULES['NBA']['slots'])
    sc = mean + 0.5 * (p85 - mean)
    games = {}
    for k, p in enumerate(ps): games.setdefault(p['game'], []).append(k)
    for g, ks in games.items():
        pool = sorted(set(pool) | set(sorted(ks, key=lambda k: -sc[k])[:4]))
    gen = Gen(ps, stack=3, pool=pool)
    cands, seen = [], set()
    want = a.n * 4
    for tries in range(want * 2):
        if len(cands) >= want: break
        w = UPS[tries % 4]
        L = gen.solve(mean + w * (p85 - mean))
        if L is None: break
        gen.cut(L, 3)
        if tuple(L) in seen: continue
        seen.add(tuple(L)); cands.append((L, w))
    si = lambda L: [ps[k]['si'] for k in L]
    strip = lambda c: {k: v for k, v in c.items() if k != 'idx'} | {'si': si(c['idx'])}
    out = {}
    for sd in SEEDS:
        dr, _ = draws_for(s, ps, i, sd)
        cs = [_stats(L, ps, dr, w) for L, w in cands]
        try:
            ch = select({'sport': 'NBA', 'date': s['date']}, ps, dr, cs, o, fill=True)
            out[sd] = ([strip(c) for c in cs], [strip(c) for c in ch], time.time() - t)
        except Exception as e:
            out[sd] = (None, None, repr(e))
    return (s['slate_id'], out)

if __name__ == '__main__':
    from multiprocessing import Pool
    idx = list(range(len(N.slates())))
    PART = a.out + '.part'
    res = pickle.load(open(PART, 'rb')) if os.path.exists(PART) else {}   # sid -> {seed: (cands, chosen, t)}
    todo = [i for i in idx if N.slates()[i]['slate_id'] not in res]
    if a.arm != 'box':
        todo = [i for i in todo if os.path.exists(f"{SIMS}/{N.slates()[i]['slate_id']}.npz")]
    with Pool(a.workers) as p:
        for k, r in enumerate(p.imap_unordered(one, todo)):
            if r: res[r[0]] = r[1]
            if k % 10 == 0: pickle.dump(res, open(PART, 'wb'))
    pickle.dump(res, open(PART, 'wb'))
    for sd in SEEDS:      # per-seed files in the run_live format: sid -> (cands, chosen, t)
        pickle.dump({sid: v[sd] for sid, v in res.items() if sd in v}, open(a.out.replace('.pkl', f'_s{sd}.pkl'), 'wb'))
    print('done', len(res))
