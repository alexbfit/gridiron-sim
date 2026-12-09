"""Showdown on the 53 real 2024 DK Showdown contests (sd2024.pkl) with the props synthetic means (props_synthk2_sc_2024).
Arms: live (the live Showdown sim's draws in the synthetic set) vs pbp (play-by-play, mean-matched to the same means), 3 seeds.
Candidates: every CPT + 5 FLEX lineup under the cap with both teams, top 4,000 by mean (same for all arms). Rank by near97
(share of draws within 97% of the draw's best candidate), ties by mean. Grade N = 150 / 20 / 3 on the real field."""
import pickle, numpy as np, itertools, sys, os, warnings, collections
warnings.filterwarnings('ignore')
import pandas as pd
import slate
from multiprocessing import Pool
SD = pickle.load(open('/mnt/project-files/research/showdown-cache/sd2024.pkl', 'rb'))
SY = pickle.load(open('/mnt/project-files/research/showdown-cache/props_synthk2_sc_2024.pkl', 'rb'))
G = pd.read_csv('/root/nfl/games.csv')
OUT = '/root/arms/sd'; os.makedirs(OUT, exist_ok=True)
ARM = os.environ.get('ARM', 'pbp')
def game_lab(gk, teams):
    g = SY[gk]; wk = int(gk.split('_')[1]); a, b = [slate.tm(t) for t in teams]
    r = G[(G.season == 2024) & (G.week == wk) & (((G.home_team == a) & (G.away_team == b)) | ((G.home_team == b) & (G.away_team == a)))].iloc[0]
    P = {}
    for i, p in enumerate(g['pl']):
        t = slate.tm(p['team']); P[i] = {'name': p['name'].replace(' DST', ''), 'pos': p['pos'], 'team': t, 'opp': b if t == a else a, 'proj': p['proj'], 'salary': 0, 'game': '_'.join(sorted([a, b]))}
    return {'date': r.gameday, 'P': P, 'cid': gk}, g
def sim_game(arg):
    gk, teams, seed = arg; fn = f'{OUT}/{ARM}_{gk}_{seed}.pkl'; slate.USE_INFO = ARM == 'pbpi'; slate.NO_SNAP = True
    if os.path.exists(fn): return fn
    lab, g = game_lab(gk, teams); tgt = {i: p['proj'] for i, p in lab['P'].items()}
    lab['P'] = {i: dict(p) for i, p in lab['P'].items()}
    X, dg = slate.run_slate(lab, tgt, N=10000, iters=4, pilot=1500, shocks=(0.06, 0, 0), seed=seed)
    Y, fb = [], 0
    for i, p in lab['P'].items():
        x = X.get(f'K_{p["team"]}') if p['pos'] == 'K' else X.get(i)
        if x is None or (p['pos'] != 'DST' and x.mean() < max(.3, .25 * tgt[i])):
            x = np.resize(g['X'][:, i], 10000); fb += 1
        x = np.asarray(x, float); Y.append(x + (tgt[i] - x.mean()) if p['pos'] == 'DST' else x * (tgt[i] / x.mean()))
    pickle.dump({'Y': np.stack(Y, 1).astype(np.float32), 'fb': fb, 'diag': dg}, open(fn, 'wb')); return fn
def cands(c, g):
    names = {}
    for i, s in enumerate(c['ss']): names.setdefault(s['name'], []).append((i, int(s['salary'])))
    pl = g['pl']; n = len(pl); sal = np.zeros(n); act = np.zeros(n)
    def look(nm):
        for k in (nm, nm + ' Jr.', nm.replace(' Jr.', ''), nm + ' II', nm + ' III'):
            if k in names: return names[k]
        return None
    team_name = {'DST': None}
    for i, p in enumerate(pl):
        e = look(p['name'])
        if e is None and p['pos'] == 'DST':
            e = next((v for k, v in names.items() if all(c['ss'][j]['team'] == p['team'] for j, _ in v) and k.endswith('s') and len(k.split()) == 1), None)
        if e is None: sal[i] = 99999; continue
        sal[i] = min(s for _, s in e); act[i] = next((float(c['act_ss'][j]) for j, _ in e if j in c['act_ss']), float(p['act']))
    mu = np.array([p['proj'] for p in pl]); team = np.array([p['team'] for p in pl])
    L = []
    for cp in range(n):
        rest = [j for j in range(n) if j != cp]
        for f in itertools.combinations(rest, 5):
            s = 1.5 * sal[cp] + sal[list(f)].sum()
            if s > 50000: continue
            tt = {team[cp]} | set(team[list(f)])
            if len(tt) < 2: continue
            L.append((cp,) + f)
    L = np.array(L); m = 1.5 * mu[L[:, 0]] + mu[L[:, 1:]].sum(1); keep = np.argsort(-m)[:4000]
    L = L[keep]; A = 1.5 * act[L[:, 0]] + act[L[:, 1:]].sum(1)
    return L, m[keep], A
def scoremat(X, L):
    return 1.5 * X[:, L[:, 0]] + X[:, L[:, 1:]].sum(2) if False else 1.5 * X[:, L[:, 0]] + sum(X[:, L[:, k]] for k in range(1, 6))
def grade(c, A, picks):
    pts = np.sort(c['pts'])[::-1]; NF = len(pts); pay = np.asarray(c['pay'], float)
    a = A[picks]; rank = np.searchsorted(-pts, -a, side='left') + 1
    prize = pay[np.minimum(rank - 1, NF - 1)].sum()
    return dict(top1=int((rank <= .01 * NF).sum()), top01=int((rank <= .001 * NF).sum()), prize=float(prize), best=int(rank.min()))
def run_contest(c, seeds):
    g = SY[c['g']]; L, m, A = cands(c, g); res = {}
    mats = {('live', 0): g['X'].astype(float)}
    for s in seeds:
        for arm in ('pbp', 'pbpi'):
            fn = f'{OUT}/{arm}_{c["g"]}_{s}.pkl'
            if os.path.exists(fn): mats[(arm, s)] = pickle.load(open(fn, 'rb'))['Y'].astype(float); mats[(arm + '2k', s)] = mats[(arm, s)][:2000]
    for key, X in mats.items():
        S = scoremat(X, L); best = S.max(1, keepdims=True); nr = (S >= .97 * best).mean(0)
        order = np.lexsort((-m, -nr))
        for N in (150, 20, 3): res[key + (N,)] = grade(c, A, order[:N])
    return res
if __name__ == '__main__':
    seeds = (1, 2, 3); M = [c for c in SD if c['g'] in SY]
    jobs = sorted({(c['g'], tuple(c['teams'])) for c in M}); args = [(gk, t, s) for s in seeds for gk, t in jobs]
    if sys.argv[1:] and sys.argv[1] == 'sim':
        with Pool(4) as p:
            for r in p.imap_unordered(sim_game, args): pass
    else:
        R = {}
        for c in M: R[c['cid']] = run_contest(c, seeds)
        pickle.dump(R, open(f'{OUT}/sd_res.pkl', 'wb'))
        for N in (150, 20, 3):
            base = np.array([[R[k][('live', 0, N)][x] for x in ('top1', 'top01', 'prize')] for k in R])
            per = [np.array([[R[k][('pbp', s, N)][x] for x in ('top1', 'top01', 'prize')] for k in R]) for s in seeds if all(('pbp', s, N) in R[k] for k in R)]
            line = f'N {N:3}: live top1% {base[:, 0].sum()} top0.1% {base[:, 1].sum()} prize ${base[:, 2].sum():,.0f}'
            for arm in ('pbp', 'pbp2k', 'pbpi', 'pbpi2k'):
                for s in seeds:
                    if not all((arm, s, N) in R[k] for k in R): continue
                    v = np.array([[R[k][(arm, s, N)][x] for x in ('top1', 'top01', 'prize')] for k in R]); d = v[:, 2] - base[:, 2]
                    line += f'\n    {arm} s{s}: top1% {v[:, 0].sum()} top0.1% {v[:, 1].sum()} prize ${v[:, 2].sum():,.0f} (contests better {(d > 0).sum()} / worse {(d < 0).sum()})'
            print(line)
