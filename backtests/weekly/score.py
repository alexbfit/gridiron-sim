"""Re-score lineup ranking against the top-3 bar. Same candidates each arm; only the ranking key changes.
-> out/score.json"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths
OUT = paths.cache('weekly')
import sys, json, pickle, collections, math
import numpy as np, pandas as pd, pulp
from scipy.stats import spearmanr, poisson

from contest_sim import sample_field
from lib import *
CAP = 18; NFIELD = 4000
KEYS = ["proj", "p90", "p95", "p98", "p99", "cvar99", "max", "k1", "k2", "k3", "k4", "k5", "k8", "z240", "sd", "p_top1", "p_top01", "p_beat", "own_lo"]

def cand_keys(cands, P, draws, S, Fs):
    T = totals(cands, draws, S); mean, sd = T.mean(1), T.std(1)
    q = np.percentile(T, [90, 95, 98, 99], axis=1); srt = np.sort(T, axis=1)
    below = np.empty(T.shape, dtype=np.int32)
    for s in range(S): below[:, s] = np.searchsorted(Fs[:, s], T[:, s], side='left')
    fr = below / Fs.shape[0]
    return dict(proj=np.array([sum(P[i]['proj'] for i in c) for c in cands]), p90=q[0], p95=q[1], p98=q[2], p99=q[3], cvar99=srt[:, -20:].mean(1), max=srt[:, -1],
                k1=mean + 1.2816 * sd, k2=mean + 2 * sd, k3=mean + 3 * sd, k4=mean + 4 * sd, k5=mean + 5 * sd, k8=mean + 8 * sd, z240=(mean - 240) / sd, sd=sd, p_top1=(fr >= .99).mean(1) + 1e-6 * q[0], p_top01=(fr >= .999).mean(1) + 1e-6 * q[0],
                p_beat=(below >= Fs.shape[0]).mean(1) + 1e-6 * q[0], own_lo=-np.array([sum(P[i]['own'] for i in c) for c in cands]), mean=mean)

def select(cands, key, n=50, cap=CAP):
    order = np.argsort(-key, kind='mergesort'); c = cap
    while True:
        used, kept = collections.Counter(), []
        for k in order:
            if len(kept) >= n: break
            if all(used[i] < c for i in cands[k]):
                kept.append(int(k)); used.update(cands[k])
        if len(kept) >= n or c > 50: return kept
        c += 1

def hindsight(P, rules_on):
    pool = [i for i, r in P.items() if (r['act'] or 0) > 0 or r['proj'] > 0]
    x = {i: pulp.LpVariable(f"x{i}", cat='Binary') for i in pool}
    pr = pulp.LpProblem('h', pulp.LpMaximize); pr += pulp.lpSum((P[i]['act'] or 0) * x[i] for i in pool)
    by = lambda f: [x[i] for i in pool if f(P[i])]
    pr += pulp.lpSum(P[i]['salary'] * x[i] for i in pool) <= 50000; pr += pulp.lpSum(x.values()) == 9
    pr += pulp.lpSum(by(lambda p: p['pos'] == 'QB')) == 1; pr += pulp.lpSum(by(lambda p: p['pos'] == 'DST')) == 1
    pr += pulp.lpSum(by(lambda p: p['pos'] == 'RB')) >= 2; pr += pulp.lpSum(by(lambda p: p['pos'] == 'RB')) <= 3
    pr += pulp.lpSum(by(lambda p: p['pos'] == 'WR')) >= 3; pr += pulp.lpSum(by(lambda p: p['pos'] == 'WR')) <= 4
    pr += pulp.lpSum(by(lambda p: p['pos'] == 'TE')) >= 1; pr += pulp.lpSum(by(lambda p: p['pos'] == 'TE')) <= (1 if rules_on else 2)
    if rules_on:
        for t in {P[i]['team'] for i in pool}: pr += pulp.lpSum(by(lambda p, t=t: p['team'] == t)) <= 4
        for q in [i for i in pool if P[i]['pos'] == 'QB']:
            pr += pulp.lpSum(by(lambda p, q=q: p['team'] == P[q]['team'] and p['pos'] in ('WR', 'TE'))) >= 2 * x[q]
            pr += pulp.lpSum(by(lambda p, q=q: p['team'] == P[q]['opp'] and p['pos'] in ('RB', 'WR', 'TE'))) >= x[q]
            pr += pulp.lpSum(by(lambda p, q=q: p['team'] == P[q]['team'] and p['pos'] == 'RB')) + 3 * x[q] <= 3
        for dd in [i for i in pool if P[i]['pos'] == 'DST']:
            pr += pulp.lpSum(by(lambda p, dd=dd: p['pos'] != 'DST' and p['team'] == P[dd]['opp'])) + 8 * x[dd] <= 8
    pr.solve(pulp.PULP_CBC_CMD(msg=0))
    ids = [i for i in pool if x[i].value() and x[i].value() > .5]
    return float(sum(P[i]['act'] or 0 for i in ids)), ids

res = dict(weeks={}, arms={}, cal=[], cand=[])
TAGS = ['bb2', 's3']
import os
for W in ([int(x) for x in os.environ["ONLY"].split(",")] if os.environ.get("ONLY") else WEEKS):
    try: base, pools, P, M, S, draws = load_week(W)
    except FileNotFoundError: continue
    has_field = W in BARS
    real_own = {}
    if has_field:
        real_own, diffs = apply_real_points(W, P); fpts = pickle.load(open(f'{OUT}/field_{W}.pkl', 'rb')); N = len(fpts); b = BARS[W]
    act = lambda c: sum(P[i]['act'] or 0 for i in c)
    # the field the builder would have pictured (projected ownership), for the field-based keys
    rng = np.random.default_rng(7)
    rows = [dict(site_player_id=i, position=r['pos'], team=r['team'], opponent=r['opp'], salary=r['salary']) for i, r in P.items()
            if r['proj'] > 0 and r['status'] not in ('OUT', 'IR', 'O', 'D', 'PUP', 'SUS') and (r['own'] > 0 or r['proj'] >= 3)]
    own_map = {i: P[i]['own'] for i in P}
    field = sample_field(rows, own_map, 50000, NFIELD, rng, max_team=4)
    Fs = np.sort(totals(field, draws, S), axis=0)
    wk = dict(seeds=sorted(pools), has_field=has_field)
    for seed, pl in sorted(pools.items()):
        cands = pl['cands']; K = cand_keys(cands, P, draws, S, Fs); a = np.array([act(c) for c in cands])
        native = set(map(tuple, pl['kept'])); mine = select(cands, K['p90'])
        wk.setdefault('native_match', []).append(len(native & {tuple(cands[k]) for k in mine}))
        def grade(arm, lineups, proj_, own_, sd_, mean_):
            pts = np.array([act(c) for c in lineups])
            for sub, idx in (("all50", range(50)), ("top20", range(20)), ("every_other", range(0, 40, 2))):
                idx = [i for i in idx if i < len(pts)]; p = pts[idx]
                r = dict(arm=arm, sub=sub, week=W, seed=seed, avg=float(p.mean()), best=float(p.max()), proj=proj_, own=own_, sd=sd_, mean=mean_)
                if has_field:
                    below = np.searchsorted(fpts, p, side='left'); rank = np.maximum(1, N - below)
                    r.update(n_top1=int((p >= b['top1']).sum()), n_top01=int((p >= b['top01']).sum()), n_r100=int((rank <= 100).sum()), n_top10=int((p >= b['top10']).sum()),
                             best_rank=int(rank.min()), gap3=float(p.max() - b['third']), gap01=float(p.max() - b['top01']), q_best=float(rank.min() / N),
                             qs=[float(x) for x in np.sort(rank / N)[:5]])
                    if sub == 'all50': r['q_order'] = [float(x) for x in rank / N]
                res['arms'].setdefault(arm, []).append(r)
        live = None
        NT = totals(pl['kept'], draws, S); grade('native', pl['kept'], float(np.mean([sum(P[i]['proj'] for i in c) for c in pl['kept']])), float(np.mean([sum(P[i]['own'] for i in c) for c in pl['kept']])), float(NT.std(1).mean()), float(NT.mean()))
        for key in KEYS:
            kept = select(cands, K[key])
            if key == 'p90': live = [cands[k] for k in kept]
            grade(key, [cands[k] for k in kept], float(K['proj'][kept].mean()), float(-K['own_lo'][kept].mean()), float(K['sd'][kept].mean()), float(K['mean'][kept].mean()))
        for tag in TAGS:
            try: v = pickle.load(open(f'{OUT}/var_{tag}_{W}_{seed}.pkl', 'rb'))
            except FileNotFoundError: continue
            vc = v['cands']; VK = cand_keys(vc, P, draws, S, Fs)
            for key in ('p90', 'cvar99'):
                kept = select(vc, VK[key]); L = [vc[k] for k in kept]
                grade(f"{tag}:{key}", L, float(VK['proj'][kept].mean()), float(-VK['own_lo'][kept].mean()), float(VK['sd'][kept].mean()), float(VK['mean'][kept].mean()))
                if key == 'p90':
                    mix, seen = [], set()
                    for x, y in zip(live, L):
                        for z in (x, y):
                            if tuple(sorted(z)) not in seen: seen.add(tuple(sorted(z))); mix.append(z)
                    mix = mix[:50]; MT = totals(mix, draws, S)
                    grade(f"mix:{tag}", mix, float(np.mean([sum(P[i]['proj'] for i in c) for c in mix])), float(np.mean([sum(P[i]['own'] for i in c) for c in mix])), float(MT.std(1).mean()), float(MT.mean()))
        # candidate level: does the key sort winners?
        for key in KEYS:
            top = np.argsort(-K[key])[:40]
            c = dict(week=W, seed=seed, key=key, rho=float(spearmanr(K[key], a).correlation), top_avg=float(a[top].mean()), top_best=float(a[top].max()), all_avg=float(a.mean()))
            if has_field: c.update(top_n1=int((a[top] >= b['top1']).sum()), all_n1=int((a >= b['top1']).sum()), all_n01=int((a >= b['top01']).sum()), top_n01=int((a[top] >= b['top01']).sum()))
            res['cand'].append(c)
        wk.setdefault('pool_best', []).append(float(a.max()))
    if has_field:
        # is the sim's top end honest? real entries: how often did the real score clear the lineup's own sim percentiles
        F = field_lineups(W, P, n=4000, seed=7); T = totals([f[0] for f in F], draws, S); fa = np.array([f[1] for f in F])
        q = np.percentile(T, [50, 90, 98, 99], axis=1)
        res['cal'].append(dict(week=W, n=len(F), over50=float((fa > q[0]).mean()), over90=float((fa > q[1]).mean()), over98=float((fa > q[2]).mean()), over99=float((fa > q[3]).mean()),
                               over_max=float((fa > T.max(1)).mean()), z_mean=float(((fa - T.mean(1)) / T.std(1)).mean()), z_sd=float(((fa - T.mean(1)) / T.std(1)).std()),
                               sim_sd=float(T.std(1).mean()), sim_mean=float(T.mean(1).mean()), real_mean=float(fa.mean()), real_sd=float(fa.std())))
        h_r, ids_r = hindsight(P, True); h_f, ids_f = hindsight(P, False)
        wk.update(third=b['third'], first=b['first'], top01=b['top01'], top1=b['top1'], entries=N, hindsight_rules=h_r, hindsight_free=h_f,
                  hindsight_rules_lineup=[P[i]['name'] for i in ids_r], n_point_diffs=len(diffs))
    res['weeks'][W] = wk
    print(W, {k: v for k, v in wk.items() if k not in ('hindsight_rules_lineup',)}, flush=True)
json.dump(res, open(f'{OUT}/score' + ('_test' if os.environ.get('ONLY') else '') + '.json', 'w'), default=float)
