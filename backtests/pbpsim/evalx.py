"""Evaluate arms on the 32 SaberSim Milly labs: projection accuracy (raw means), role correlations vs real, tail calibration."""
import pickle, glob, numpy as np, sys, collections
from scipy.stats import spearmanr
labs = {pickle.load(open(f, 'rb'))['cid']: f for f in sorted(glob.glob('/root/lab/t375/labs/*.pkl'))}
A = '/root/arms'
import os
RAW = os.environ.get('RAW', 'pbpraw')
def L(cid): return pickle.load(open(labs[cid], 'rb'))
def accuracy():
    rows = collections.defaultdict(list)
    for cid in labs:
        lab = L(cid); P = lab['P']; yr = lab['date'][:4]
        try: pr = pickle.load(open(f'{A}/{RAW}_{cid}_1.pkl', 'rb'))['means']; br = pickle.load(open(f'{A}/boxraw_{cid}_1.pkl', 'rb'))['means']
        except FileNotFoundError: continue
        for i, p in P.items():
            if p['pos'] == 'DST' or i not in pr or i not in br: continue
            ss = float(np.mean(lab['X'][i]['ss'])); av = float(np.mean(lab['X'][i]['avg']))
            if av < 4: continue          # fantasy-relevant players only
            rows[(yr, p['pos'])].append((p['act_fix'], pr[i], br[i], ss, av, cid))
    print('MAE / corr vs actual (players with lab mean >= 4); pbp raw | box raw | SaberSim | lab avg (props+SS)')
    for yr in ('2024', '2025'):
        for pos in ('QB', 'RB', 'WR', 'TE', 'ALL'):
            r = np.array([x[:5] for k, v in rows.items() if k[0] == yr and (pos == 'ALL' or k[1] == pos) for x in v], float)
            mae = [np.abs(r[:, 0] - r[:, j]).mean() for j in range(1, 5)]; cc = [np.corrcoef(r[:, 0], r[:, j])[0, 1] for j in range(1, 5)]
            bias = [(r[:, j] - r[:, 0]).mean() for j in range(1, 5)]
            print(f'{yr} {pos:3} n {len(r):4}  MAE ' + ' | '.join(f'{x:5.2f}' for x in mae) + '   r ' + ' | '.join(f'{x:.3f}' for x in cc) + '   bias ' + ' | '.join(f'{x:+.2f}' for x in bias))
ROLES = [('QB', 0), ('RB', 0), ('WR', 0), ('WR', 1), ('TE', 0), ('DST', 0)]
def roles(P, ids, key):
    out = {}
    for i in ids:
        p = P[i]; out.setdefault((p['team'], p['pos']), []).append((key[i], i))
    R = {}
    for (team, pos), v in out.items():
        v.sort(reverse=True)
        for r, (_, i) in enumerate(v[:2]): R[(team, pos, r)] = i
    return R
def corr_tails(arms=('cop', 'box', 'pbp'), seed=1):
    pairs = collections.defaultdict(lambda: collections.defaultdict(list)); real = collections.defaultdict(list)
    pit = collections.defaultdict(lambda: collections.defaultdict(list))
    for cid in labs:
        lab = L(cid); P = lab['P']
        M = {}
        try:
            for a in arms:
                M[a] = {i: np.asarray(lab['X'][i]['avg']) for i in P} if a == 'cop' else {k: np.resize(v, 10000) for k, v in pickle.load(open(f'{A}/{a}_{cid}_{seed}.pkl', 'rb'))['Y'].items()}
        except FileNotFoundError: continue
        mean = {i: float(np.mean(lab['X'][i]['avg'])) for i in P}; R = roles(P, list(P), mean)
        games = collections.defaultdict(set)
        for i, p in P.items(): games[p['game']].add(p['team'])
        for g, tms in games.items():
            if len(tms) != 2: continue
            t1, t2 = sorted(tms)
            for tA, tB in ((t1, t2), (t2, t1)):
                slots = [((tA,) + r, 'own') for r in ROLES] + [((tB,) + r, 'opp') for r in ROLES]
                for x in range(len(ROLES)):
                    for y in range(x + 1, len(slots)):
                        (ka, _), (kb, side) = slots[x], slots[y]
                        ia, ib = R.get(ka), R.get(kb)
                        if ia is None or ib is None: continue
                        name = f'{ka[1]}{ka[2] + 1}-{"opp" if side == "opp" else ""}{kb[1]}{kb[2] + 1}'
                        real[name].append((P[ia]['act_fix'] - mean[ia], P[ib]['act_fix'] - mean[ib]))
                        for a in arms: pairs[name][a].append(np.corrcoef(M[a][ia], M[a][ib])[0, 1])
        for i, p in P.items():
            if mean[i] < 4: continue
            for a in arms:
                x = M[a][i]; pit[(p['pos'])][a].append(((x < p['act_fix']).mean(), p['act_fix'] >= np.percentile(x, 99), p['act_fix'] >= np.percentile(x, 90), p['act_fix'] <= np.percentile(x, 10)))
    print('\nrole correlation: real (pooled residuals vs lab mean, n games) vs arms (mean within-sim corr)')
    rmse = collections.defaultdict(list)
    for name in sorted(real, key=lambda n: -len(real[n])):
        r = np.array(real[name]);
        if len(r) < 150: continue
        rc = np.corrcoef(r.T)[0, 1]; se = 1 / np.sqrt(len(r))
        sims = {a: np.mean(pairs[name][a]) for a in arms}
        for a in arms: rmse[a].append((sims[a] - rc) ** 2)
        print(f'{name:14} real {rc:+.3f} (se {se:.3f}, n {len(r)})  ' + '  '.join(f'{a} {sims[a]:+.3f}' for a in arms))
    print('RMSE vs real over pairs: ' + '  '.join(f'{a} {np.sqrt(np.mean(v)):.3f}' for a, v in rmse.items()))
    print('\ntails (players with mean >= 4): share of actuals >= sim p99 (ideal .01), >= p90 (.10), <= p10 (.10)')
    for pos, d in pit.items():
        print(pos, '  '.join(f'{a}: p99 {np.mean([z[1] for z in v]):.3f} p90 {np.mean([z[2] for z in v]):.3f} p10 {np.mean([z[3] for z in v]):.3f}' for a, v in d.items()))
if __name__ == '__main__':
    w = sys.argv[1] if len(sys.argv) > 1 else 'all'
    if w in ('acc', 'all'): accuracy()
    if w in ('corr', 'all'): corr_tails()
