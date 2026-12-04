"""What the real top finishers looked like in our own numbers. Per week: the top 10 real lineups ->
our projection, where that sits among our own candidates, our sim's view, structure, rule fit, ownership, who boomed."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths
OUT = paths.cache('weekly')
import sys, json, pickle, collections
import numpy as np, pandas as pd
from lib import *
res = {}
for W in FIELD_WEEKS:
    try: base, pools, P, M, S, draws = load_week(W)
    except FileNotFoundError: continue
    bn = byname(P)
    real_own, diffs = apply_real_points(W, P)
    cand = [c for s in pools for c in pools[s]['cands']]; kept = pools[7]['kept']
    CT = totals(cand, draws, S); c_proj = np.array([sum(P[i]['proj'] for i in c) for c in cand]); c_p90 = np.percentile(CT, 90, axis=1)
    c_act = np.array([sum(P[i]['act'] or 0 for i in c) for c in cand])
    exp_c = collections.Counter(i for c in cand for i in c); exp_k = collections.Counter(i for c in kept for i in c)
    pool_ok = {i for i, r in P.items() if r['proj'] > 0 and r['status'] not in ('OUT', 'IR', 'D', 'PUP', 'SUS', 'O')}
    F = field_lineups(W, P, n=0, top=10)
    rows = []
    for ids, pts, rk in F:
        T = totals([ids], draws, S)[0]; pr = sum(P[i]['proj'] for i in ids); r = rules(ids, P)
        booms = [(P[i]['name'], P[i]['pos'], P[i]['salary'], round(P[i]['proj'], 1), P[i]['act'], round(real_own.get(i, 0), 1), round(P[i]['own'], 1), exp_c[i], exp_k[i]) for i in ids]
        rows.append(dict(rank=rk, pts=pts, proj=round(pr, 1), proj_pct_in_cands=round(float((c_proj < pr).mean()), 3), p90=round(float(np.percentile(T, 90)), 1),
                         p90_pct_in_cands=round(float((c_p90 < np.percentile(T, 90)).mean()), 3), sim_mean=round(float(T.mean()), 1), sim_sd=round(float(T.std()), 1),
                         sim_max=round(float(T.max()), 1), z=round(float((pts - T.mean()) / T.std()), 2), sim_p_ge=float((T >= pts).mean()),
                         real_own=round(sum(real_own.get(i, 0) for i in ids)), proj_own=round(sum(P[i]['own'] for i in ids)),
                         n_le5=sum(1 for i in ids if real_own.get(i, 0) <= 5), n_ge20=sum(1 for i in ids if real_own.get(i, 0) >= 20),
                         not_in_pool=[P[i]['name'] for i in ids if i not in pool_ok], never_cand=[P[i]['name'] for i in ids if exp_c[i] == 0],
                         n_in_cands=sum(1 for i in ids if exp_c[i] > 0), best_overlap_cand=int(max(len(set(ids) & set(c)) for c in cand)),
                         best_overlap_kept=int(max(len(set(ids) & set(c)) for c in kept)), players=booms, **r))
    res[W] = dict(rows=rows, n_cands=len(cand), cand_proj=[float(np.percentile(c_proj, q)) for q in (5, 50, 95)], cand_best_act=float(c_act.max()),
                  kept_best_act=float(max(sum(P[i]['act'] or 0 for i in c) for c in kept)), kept_proj=float(np.mean([sum(P[i]['proj'] for i in c) for c in kept])))
    b = BARS[W]
    print(f"\nwk{W}: entries {b['entries']:,} | 1st {b['first']:.1f} 3rd {b['third']:.1f} | our kept best {res[W]['kept_best_act']:.1f} | best of {len(cand)} candidates {res[W]['cand_best_act']:.1f} | cand proj 5/50/95% {res[W]['cand_proj']}")
    for x in rows[:5]:
        print(f"  #{x['rank']} {x['pts']:.1f} | our proj {x['proj']} (above {x['proj_pct_in_cands']:.0%} of our cands) p90 {x['p90']} ({x['p90_pct_in_cands']:.0%}) sim max {x['sim_max']} z {x['z']} | stack {x['stack']} back {x['back']} te {x['te']} qbrb {x['qb_rb']} dstvs {x['dst_vs']} ok {x['ok']} | sal {x['salary']} | own real {x['real_own']} proj {x['proj_own']} | <=5%: {x['n_le5']} | in cands {x['n_in_cands']}/9 overlap cand {x['best_overlap_cand']} kept {x['best_overlap_kept']} | not in pool {x['not_in_pool']}")
json.dump(res, open(f'{OUT}/anat.json', 'w'), indent=1, default=float)
