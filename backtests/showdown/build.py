import os, sys; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths
paths.enter('showdown/2026-12-03')
import csv, json, sys, itertools, collections
import numpy as np

import props as pr
from common import norm_name
rng = np.random.default_rng(7)
rows = [r for r in csv.DictReader(open('sal.csv', encoding='utf-8-sig'))]
flex = {r['Name']: r for r in rows if r['Roster Position'] == 'FLEX'}
cpt_id = {r['Name']: r['Name + ID'] for r in rows if r['Roster Position'] == 'CPT'}
kal = json.load(open('kalshi.json'))
IMPL = {"KC": 22.25, "LAR": 20.75}; OPP = {"KC": "LAR", "LAR": "KC"}
P = {}
for name, r in flex.items():
    pos, team, sal = r['Position'], r['TeamAbbrev'], int(r['Salary'])
    if r['Status'] in ('IR', 'O', 'OUT'): continue
    k = kal.get(norm_name(name)) or kal.get(norm_name(name).replace(' iii', '').replace(' iv', ''))
    proj = None
    if pos in ('QB', 'RB', 'WR', 'TE') and k and (k['lines'] or k.get('td')):
        lines = dict(k['lines'])
        if 'player_receptions' in lines and 'player_reception_yds' not in lines:
            lines['player_reception_yds'] = lines['player_receptions'] * {'RB': 7.0, 'WR': 11.5, 'TE': 10.0}.get(pos, 9.0)
        proj = pr.calibrated(pos, pr.raw_points(lines, k.get('td') or 0.0))
        if not k['lines']: proj = min(proj, 2.0)
    elif pos == 'K':
        proj = {"Justin Tucker": 0.33 * IMPL['KC'] + 0.7, "Brandon McManus": 0.33 * IMPL['LAR'] + 0.7}.get(name)
    elif pos == 'DST':
        proj = max(1.5, 11 - 0.3 * IMPL[OPP[team]]) + 1.5
    if proj is None or proj < 1.0: continue
    P[name] = dict(pos=pos, team=team, sal=sal, proj=float(proj), avg=float(r['AvgPointsPerGame'] or 0), id=r['Name + ID'])
names = sorted(P, key=lambda n: -P[n]['proj'])
for n in names: print(f"{n:22} {P[n]['pos']:3} {P[n]['team']:3} ${P[n]['sal']:>6} proj {P[n]['proj']:5.1f}  avg {P[n]['avg']:5.1f}  pts/$1k {P[n]['proj']/P[n]['sal']*1000:4.2f}")
# ---- correlated sim: Gaussian copula, gamma marginals
CV = {'QB': 0.38, 'RB': 0.62, 'WR': 0.72, 'TE': 0.78, 'K': 0.55, 'DST': 0.85}
n = len(names); C = np.eye(n)
def rho(a, b):
    A, B = P[a], P[b]; same = A['team'] == B['team']; pa, pb = A['pos'], B['pos']; pair = {pa, pb}
    rec = ('WR', 'TE')
    if same:
        if 'QB' in pair and (pa in rec or pb in rec): return 0.38
        if 'QB' in pair and 'RB' in pair: return 0.10
        if pa in rec and pb in rec: return -0.08
        if pair == {'RB'}: return -0.30
        if 'RB' in pair and (pa in rec or pb in rec): return -0.05
        if 'K' in pair and 'QB' in pair: return 0.15
        if 'K' in pair: return 0.03
        if 'DST' in pair and 'RB' in pair: return 0.18
        if 'DST' in pair: return 0.02
    else:
        if pair == {'QB'}: return 0.18
        if 'DST' in pair and 'QB' in pair: return -0.38
        if 'DST' in pair and ('WR' in pair or 'TE' in pair): return -0.22
        if 'DST' in pair and 'RB' in pair: return -0.18
        if 'DST' in pair and 'K' in pair: return -0.20
        if pair == {'DST'}: return 0.10
        if 'QB' in pair and (pa in rec or pb in rec): return 0.10
        if pa in rec and pb in rec: return 0.06
    return 0.0
for i, a in enumerate(names):
    for j, b in enumerate(names):
        if i < j: C[i, j] = C[j, i] = rho(a, b)
w, V = np.linalg.eigh(C); C = (V * np.clip(w, 1e-3, None)) @ V.T; d = np.sqrt(np.diag(C)); C = C / d[:, None] / d[None, :]
S = 20000; Z = rng.multivariate_normal(np.zeros(n), C, size=S)
from scipy.stats import norm, gamma
U = norm.cdf(Z); X = np.zeros((S, n), dtype=np.float32)
for j, nm in enumerate(names):
    mu = P[nm]['proj']; cv = CV[P[nm]['pos']] * (1.0 if mu >= 8 else 1.0 + (8 - mu) * 0.08); k = 1 / cv ** 2
    X[:, j] = gamma.ppf(U[:, j], a=k, scale=mu / k)
    if P[nm]['pos'] == 'DST': X[:, j] -= 1.0  # DST can go negative-ish; keep mean close
np.save('X.npy', X); json.dump(dict(names=names, P=P, cpt_id=cpt_id), open('pool.json', 'w'))
print("sim means check:", {nm: round(float(X[:, j].mean()), 1) for j, nm in enumerate(names[:8])})
