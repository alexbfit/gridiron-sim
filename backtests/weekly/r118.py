"""Round 118: joint tails by pair type. Weeks 3-13, seed-7 stored matrix, pool players with proj >= 6 (non-DST plus DST).
For each same-game pair, the sim's P(both beat their own sim p80) vs the real indicator (both actuals >= own sim p80).
Pair types: same-team QB-WR1/2/3, QB-TE, QB-RB, WR-WR, RB-WR, opponent QB-QB, QB-oppWR, RB-oppRB, DST-oppQB, DST-ownRB.
Ratio real/sim with a bootstrap over weeks."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
import pickle, collections
import numpy as np
OUT = paths.cache('weekly'); acc = collections.defaultdict(list)
for W in range(3, 14):
    d = pickle.load(open(f'{OUT}/pool_{W}_7.pkl', 'rb')); P = d['players']; M = d['matrix']
    xs = [i for i, p in P.items() if i in M and p['proj'] >= 6 and p['status'] != 'OUT']
    rk = {}
    for t in {P[i]['team'] for i in xs}:
        for pos in ('WR', 'RB', 'TE'):
            s = sorted([i for i in xs if P[i]['team'] == t and P[i]['pos'] == pos], key=lambda i: -P[i]['proj'])
            for r, i in enumerate(s): rk[i] = r + 1
    q80 = {i: np.percentile(M[i], 80) for i in xs}; hit = {i: M[i] >= q80[i] for i in xs}; real = {i: (P[i]['act'] or 0) >= q80[i] for i in xs}
    for a in range(len(xs)):
        for b in range(a + 1, len(xs)):
            i, j = xs[a], xs[b]; pi, pj = P[i], P[j]
            if pi['game'] != pj['game']: continue
            same = pi['team'] == pj['team']; ps = sorted([pi['pos'] + (str(rk.get(i, '')) if pi['pos'] == 'WR' else ''), pj['pos'] + (str(rk.get(j, '')) if pj['pos'] == 'WR' else '')])
            key = ("same " if same else "opp ") + "-".join(ps)
            if not same and 'QB' in ps[0] + ps[1] and any(x.startswith('WR') for x in ps): key = "opp QB-WR"
            acc[key].append((W, float((hit[i] & hit[j]).mean()), float(real[i] and real[j]), float(hit[i].mean() * hit[j].mean()), float(real[i]), float(real[j])))
rows = []
for k, v in acc.items():
    v = np.array(v)
    if len(v) < 40: continue
    sim, rl, ind = v[:, 1].mean(), v[:, 2].mean(), v[:, 3].mean(); ws = np.unique(v[:, 0]); rng = np.random.default_rng(0); bs = []
    for _ in range(500):
        pick = rng.choice(ws, len(ws)); m = np.concatenate([v[v[:, 0] == w] for w in pick]); bs.append(m[:, 2].mean() / max(m[:, 1].mean(), 1e-9))
    rind = v[:, 4].mean() * v[:, 5].mean(); rows.append((k, len(v), sim, rl, ind, rl / sim, np.percentile(bs, 5), np.percentile(bs, 95), rind, v[:,4].mean(), v[:,5].mean()))
for r in sorted(rows, key=lambda r: -r[5]): print(f"{r[0]:16} n {r[1]:5} sim lift {r[2]/r[4]:.2f} | real joint {r[3]:.3f} real-indep {r[8]:.3f} (marg {r[9]:.2f},{r[10]:.2f}) real lift {r[3]/max(r[8],1e-9):.2f} | real/sim {r[5]:.2f} [90% {r[6]:.2f}-{r[7]:.2f}]")
