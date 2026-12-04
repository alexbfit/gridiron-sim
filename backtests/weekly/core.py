"""Core-lock backtest: lock a core of 3 or 4 players into all 20 lineups and let the builder fill the rest.
Usage: core.py <week> <seed>  ->  out/core_<week>_<seed>.pkl   (needs out/pool_<week>_<seed>.pkl and pool_<week>_7.pkl)"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths
OUT = paths.cache('weekly')
import sys, json, shlex, pickle, time, shutil, copy, collections
import numpy as np

import hx, build_lineups as bl, ext_projections as xp
W, SEED = int(sys.argv[1]), int(sys.argv[2]); KEY = f"DK-2026-{W:02d}-main"; OUT = paths.cache('weekly')
t0 = time.time()
base = pickle.load(open(f'{OUT}/pool_{W}_7.pkl', 'rb')); pl = base if SEED == 7 else pickle.load(open(f'{OUT}/pool_{W}_{SEED}.pkl', 'rb'))
P, M = base['players'], base['matrix']; S = len(next(iter(M.values())))
draws = lambda i: M[i] if i in M else np.full(S, P[i]['proj'], dtype=np.float32)
def k3(ids):
    t = sum(draws(i) for i in ids); return float(t.mean() + 3 * t.std())
cands = pl['cands']; key = np.array([k3(c) for c in cands])
def select(n=50, cap=18):
    order = np.argsort(-key, kind='mergesort'); c = cap
    while True:
        used, kept = collections.Counter(), []
        for k in order:
            if len(kept) >= n: break
            if all(used[i] < c for i in cands[k]): kept.append(int(k)); used.update(cands[k])
        if len(kept) >= n or c > 50: return [cands[k] for k in kept]
        c += 1
live50 = select()
def legal(core):
    """keep a core the roster can hold: one QB, one TE (max-te 1), at most 3 RB / 4 WR, no DST"""
    out, cnt = [], collections.Counter()
    for i in core:
        pos = P[i]['pos']
        if pos == 'DST' or cnt[pos] >= {'QB': 1, 'TE': 1, 'RB': 3, 'WR': 4}[pos]: continue
        out.append(i); cnt[pos] += 1
    return out
use = collections.Counter(i for L in live50 for i in L)
by_use = legal(sorted((i for i in use), key=lambda i: (-use[i], -P[i]['proj'])))
top1 = live50[0]; qb = next(i for i in top1 if P[i]['pos'] == 'QB')
mates = sorted((i for i in top1 if P[i]['team'] == P[qb]['team'] and P[i]['pos'] in ('WR', 'TE')), key=lambda i: -P[i]['proj'])[:2]
backs = sorted((i for i in top1 if P[i]['team'] == P[qb]['opp'] and P[i]['pos'] in ('RB', 'WR', 'TE')), key=lambda i: -P[i]['proj'])[:1]
ok = [i for i, r in P.items() if r['proj'] > 0 and r['status'] not in ('OUT', 'IR', 'O', 'D', 'PUP', 'SUS')]
by_own = legal(sorted(ok, key=lambda i: -P[i]['own']))
by_val = legal(sorted((i for i in ok if P[i]['proj'] >= 10), key=lambda i: -P[i]['proj'] / P[i]['salary']))
by_boom = legal(sorted((i for i in ok if P[i]['proj'] >= 8 and P[i]['act'] is not None), key=lambda i: -(P[i]['act'] - P[i]['proj'])))
CORES = {"model3": by_use[:3], "model4": by_use[:4], "stack3": [qb] + mates, "stack4": [qb] + mates + backs, "chalk3": by_own[:3], "value3": by_val[:3]}
if SEED == 7: CORES["hindsight3"] = by_boom[:3]
slate0 = hx.slate_of(KEY); rest = hx.HistRest(slate0)
flags, info = xp.choose(rest, KEY, out_dir=OUT)
pf = f"{OUT}/extc_{W}_{SEED}.csv"
if info.get("file"): shutil.copy(info["file"], pf); flags = flags.replace(info["file"], pf)
client = bl.get_client(); slate, rows, ext, own_model, matrix = bl.load_board(client, KEY)
name_of = {str(r['site_player_id']): r['player_name'] for r in rows}
res = dict(week=W, seed=SEED, live50=live50, cores={}, arms={}, info={})
for arm, core in CORES.items():
    t1 = time.time()
    a = bl.parse_args(shlex.split(f"--slate-key {KEY} --contest gpp --n 20 --candidates 8 --stack 2 --bringback --max-exp 0.35 --min-uniq 4 --fade 0 --seed {SEED} --rank k3 " + flags))
    a.lock = [name_of[i] for i in core]
    r2 = copy.deepcopy(rows); m2 = {k: np.array(v, dtype=np.float32, copy=True) for k, v in matrix.items()}
    try:
        kept, *_ = bl.build(a, slate, r2, ext, own_model, m2, quiet=True)
        L = [[str(i) for i in x['ids']] for x in kept]
        bad = sum(1 for x in L if not set(core) <= set(x))
    except SystemExit as e:
        L, bad = [], -1
    res['cores'][arm] = core; res['arms'][arm] = L; res['info'][arm] = dict(n=len(L), missing_core=bad, secs=round(time.time() - t1))
    print(f"  {arm:11} core {[P[i]['name'].strip() + ' ' + P[i]['pos'] for i in core]} -> {len(L)} lineups (core missing in {bad}) {time.time()-t1:.0f}s", flush=True)
pickle.dump(res, open(f'{OUT}/core_{W}_{SEED}.pkl', 'wb'))
print(f"wk{W} seed {SEED} done {time.time()-t0:.0f}s", flush=True)
