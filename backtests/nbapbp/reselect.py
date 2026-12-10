"""Re-select from stored pbp candidate pools (picks2 output) with variant draws/ranking; no fill pass (control = 'plain').
variants: plain (pbp draws), shuf (each player's draws permuted: same marginals, no correlation), bonus (+K to the ranking
stat when a lineup holds a team's top-2 projected players). usage: reselect.py <variant> [K]"""
import os, sys, pickle
sys.path.insert(0, os.path.expanduser('~/nbascripts'))
import numpy as np
import nbalib as N
from sports.optimize import Opts, select, _stats
from multiprocessing import Pool
var = sys.argv[1]; K = float(sys.argv[2]) if len(sys.argv) > 2 else 6.0
SIMS = os.path.expanduser('~/nbapbp/sims'); RES = os.path.expanduser('~/nbapbp/res')
BOX = var.startswith('box')
src = pickle.load(open(f'{RES}/{"box" if BOX else "pbp"}.pkl.part', 'rb'))
SEEDS = (4, 5, 6) if var == 'boxredraw' else (1, 2, 3)
S = {s['slate_id']: (i, s) for i, s in enumerate(N.slates())}

def one(sid):
    i, s = S[sid]
    ps = N.engine_players(s); back = {p['si']: k for k, p in enumerate(ps)}
    z = None if BOX else np.load(f'{SIMS}/{sid}.npz'); mu = np.array([p['proj'] for p in ps], np.float32)
    small = 0 < s['num_games'] <= 4
    o = Opts(n=20, stacks=[3], max_exp=1.0 if small else 0.35, min_uniq=3, rank='mean' if small else 'p98', candidates=4, seed=1)
    top2 = set()
    for t in {p['team'] for p in ps}:
        ix = sorted([k for k, p in enumerate(ps) if p['team'] == t], key=lambda k: -mu[k])[:2]
        if len(ix) == 2: top2.add(frozenset(ix))
    out = {}
    pools = {sd: v for sd, v in src[sid].items() if v[0] is not None}
    if not pools: return sid, out
    for sd in SEEDS:
        v = pools.get(sd) or pools[min(pools)]
        if BOX:
            _, dr = N.sim_matrix({'sport': 'NBA', 'players': ps}, 5000, seed=sd * 1000 + i, players=ps)
        else:
            dr = z['anch%d' % sd].astype(np.float32); dr = dr + (mu - dr.mean(1))[:, None]
        if var == 'shuf':
            rr = np.random.default_rng(sd * 7 + i)
            dr = np.take_along_axis(dr, rr.random(dr.shape).argsort(1), 1)
        cs = []
        for c in v[0]:
            L = sorted(back[x] for x in c['si'])
            st = _stats(L, ps, dr, c.get('w', 0.0))
            if var == 'bonus' and any(pr <= set(L) for pr in top2):
                st['p98'] += K; st['mean'] += K
            cs.append(st)
        ch = select({'sport': 'NBA', 'date': s['date']}, ps, dr, cs, o, fill=False)
        strip = lambda c: {'si': [ps[k]['si'] for k in c['idx']]}
        out[sd] = (None, [strip(c) for c in ch], 0)
    return sid, out

if __name__ == '__main__':
    with Pool(int(os.environ.get('W', 2))) as p:
        res = dict(p.imap_unordered(one, sorted(src)))
    tag = var + (str(int(K)) if var == 'bonus' else '')
    for sd in SEEDS:
        pickle.dump({sid: v[sd] for sid, v in res.items() if sd in v}, open(f'{RES}/rs_{tag}_s{sd}.pkl', 'wb'))
    print('done', len(res))
