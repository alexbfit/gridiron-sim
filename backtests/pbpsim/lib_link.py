import os, sys; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths
import sys, pickle, json, glob, collections, re
import numpy as np, pandas as pd
import hx
OUT = paths.cache('weekly')
BARS = {int(k): v for k, v in json.load(open(f'{OUT}/bars.json')).items()}
from testbed import WEEKS
FIELD_WEEKS = sorted(BARS)

def load_week(W):
    base = pickle.load(open(f'{OUT}/pool_{W}_7.pkl', 'rb'))
    pools = {7: base}
    for f in glob.glob(f'{OUT}/pool_{W}_*.pkl'):
        s = int(f.rsplit('_', 1)[1].split('.')[0])
        if s != 7: pools[s] = pickle.load(open(f, 'rb'))
    P = base['players']; M = base['matrix']; S = len(next(iter(M.values())))
    def draws(i):
        a = M.get(i); return a if a is not None else np.full(S, P[i]['proj'], dtype=np.float32)
    return base, pools, P, M, S, draws

def totals(id_lists, draws, S):
    T = np.zeros((len(id_lists), S), dtype=np.float32)
    for k, ids in enumerate(id_lists):
        for i in ids: T[k] += draws(i)
    return T

def byname(P):
    d = {}
    for i, r in P.items(): d.setdefault(r['name'].strip(), i)
    return d

def field_lineups(W, P, n=None, seed=7, top=0):
    """Real entries of the week's Play-Action contest as id lists (only fully matched ones). Returns (ids, points, rank)."""
    bn = byname(P)
    d = pd.read_csv(hx.STANDINGS[W], dtype=str, low_memory=False, usecols=['Rank', 'Points', 'Lineup'])
    e = d[d.Points.notna() & d.Lineup.notna()].copy(); e['pts'] = e.Points.astype(float)
    e = e.sort_values('pts', ascending=False).reset_index(drop=True); e['pos_rank'] = np.arange(1, len(e) + 1)
    head = e.iloc[:top]; rest = e.iloc[top:]
    if n is not None: rest = rest.sample(n=min(n, len(rest)), random_state=seed)
    out = []
    for part in (head, rest):
        for ln, pts, rk in zip(part.Lineup.values, part.pts.values, part.pos_rank.values):
            ids = [bn.get(x) for x in hx.lineup_names(ln)]
            if len(ids) == 9 and all(ids): out.append((ids, float(pts), int(rk)))
    return out

def rules(ids, P):
    """Structure of a lineup and whether our build rules allow it."""
    ps = [P[i] for i in ids]; qb = next(p for p in ps if p['pos'] == 'QB'); dst = next(p for p in ps if p['pos'] == 'DST')
    stack = sum(1 for p in ps if p['team'] == qb['team'] and p['pos'] in ('WR', 'TE'))
    back = sum(1 for p in ps if p['team'] == qb['opp'] and p['pos'] in ('RB', 'WR', 'TE'))
    te = sum(1 for p in ps if p['pos'] == 'TE'); qb_rb = sum(1 for p in ps if p['pos'] == 'RB' and p['team'] == qb['team'])
    dst_vs = sum(1 for p in ps if p['pos'] != 'DST' and p['team'] == dst['opp'])
    teams = collections.Counter(p['team'] for p in ps)
    games = collections.Counter(p['game'] for p in ps)
    return dict(stack=stack, back=back, te=te, qb_rb=qb_rb, dst_vs=dst_vs, salary=sum(p['salary'] for p in ps), max_team=max(teams.values()),
                max_game=max(games.values()), ok=bool(stack >= 2 and back >= 1 and te <= 1 and qb_rb == 0 and dst_vs == 0 and max(teams.values()) <= 4))

def real_table(W, P):
    """From the standings file: real ownership (all roster slots summed) and DraftKings' own points per player."""
    bn = byname(P)
    d = pd.read_csv(hx.STANDINGS[W], dtype=str, low_memory=False, usecols=['Player', '%Drafted', 'FPTS'])
    d = d[d.Player.notna()]
    own, fp = collections.defaultdict(float), {}
    for p, o, f in zip(d.Player.values, d['%Drafted'].values, d.FPTS.values):
        i = bn.get(p.strip())
        if i is None: continue
        own[i] += float(str(o).rstrip('%')); fp[i] = float(f)
    return dict(own), fp

def apply_real_points(W, P):
    """Grade with DraftKings' points where the standings give them (ours can differ, mostly on defenses)."""
    own, fp = real_table(W, P)
    diffs = [(P[i]['name'], P[i]['pos'], P[i]['act'], f) for i, f in fp.items() if P[i]['act'] is None or abs((P[i]['act'] or 0) - f) > 0.05]
    for i, f in fp.items(): P[i]['act'] = f
    return own, diffs
