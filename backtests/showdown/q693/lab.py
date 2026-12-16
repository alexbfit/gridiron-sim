"""Q693 lab: 12 real 2026 NFL Showdown games (wk13 SNF DAL@SEA, wk14 TNF/Sunday/MNF), SaberSim pre-lock quantile copula with
jobs/showdown.rho (as Q654), 3 seeds x 6000 draws, top 24 players by SS proj, min salary 44K. Orders saved per arm:
base = live near97 (lexsort -near, -mean); kd = near97 on a sim with real K/DST links (K-ownQB .06, K-ownDST .27, DST-oppQB -.43;
R82/R173); w05 = near97 counted with draw weights 1/(1+copies of the draw's optimum)^0.5, copies from PR 47 trained model (R88);
reserve lists for rb1 (both teams' RB1) and k2 (both kickers), each in base near97 order."""
import sys, os, pickle, numpy as np, pandas as pd
from scipy.stats import norm
sys.path.insert(0, '/tmp/fm/jobs')
import showdown as sd, field_model
QS = np.array([0, .25, .5, .75, .85, .95, .99, 1.0]); S = 6000; NP = 24; TOP = 600


def rho_kd(A, B):
    same = A["team"] == B["team"]; pair = {A["pos"], B["pos"]}
    if same and pair == {"K", "QB"}: return 0.06
    if same and pair == {"K", "DST"}: return 0.27
    if not same and pair == {"DST", "QB"}: return -0.43
    return sd.rho(A, B)


def sim(g, P, names, seed, rf):
    n = len(names); rng = np.random.default_rng(seed); C = np.eye(n)
    for i in range(n):
        for j in range(i + 1, n): C[i, j] = C[j, i] = rf(P[names[i]], P[names[j]])
    w, V = np.linalg.eigh(C); C = (V * np.clip(w, 1e-3, None)) @ V.T; d = np.sqrt(np.diag(C)); C = C / d[:, None] / d[None, :]
    U = norm.cdf(rng.multivariate_normal(np.zeros(n), C, size=S)); X = np.zeros((S, n), np.float32)
    for j, r in enumerate(g.itertuples()):
        qv = np.maximum.accumulate(np.array([min(0.0, r.p25), r.p25, r.p50, r.p75, r.p85, r.p95, r.p99, r.p99 * 1.3 + 2]))
        X[:, j] = np.interp(U[:, j], QS, qv)
    return X


def near(X, L, w=None, frac=.97, chunk=4000):
    best = np.full(X.shape[0], -1e9, np.float32); arg = np.zeros(X.shape[0], np.int64)
    for a in range(0, len(L), chunk):
        s = sd.scores(X, L[a:a + chunk]); m = s.max(1); j = s.argmax(1); up = m > best; best[up] = m[up]; arg[up] = a + j[up]
    out = np.zeros(len(L), np.float64)
    for a in range(0, len(L), chunk):
        h = sd.scores(X, L[a:a + chunk]) >= frac * best[:, None]
        out[a:a + chunk] = h.sum(0) if w is None else (h * w[:, None]).sum(0)
    return out, arg


def run(gm, seed):
    g = gm['g']; g = g[(g.proj >= 1) & g.p99.notna()].copy(); g['pos'] = [p if p in sd.CV else 'WR' for p in g.pos]
    g = g.sort_values('proj', ascending=False).head(NP).reset_index(drop=True)
    P = {r.pid: dict(team=r.team, pos=r.pos, proj=r.proj, sal=int(r.sal), csal=int(r.csal)) for r in g.itertuples()}
    names = list(g.pid)
    L, means, sals = sd.enumerate_lineups(P, names, 44000)
    pl = [dict(pos=P[k]['pos'], team=P[k]['team'], sal=P[k]['sal'], proj=P[k]['proj']) for k in names]
    cop = field_model.lineup_pf(pl, L, means, sals, field=10000, max_entries=20) * 9999
    out = dict(names=names, L=L, means=means)
    X = sim(g, P, names, seed, sd.rho); nb, arg = near(X, L)
    out['base'] = np.lexsort((-means, -nb))[:TOP]
    w = 1 / np.sqrt(1 + cop[arg]); nw, _ = near(X, L, w); out['w05'] = np.lexsort((-means, -nw))[:TOP]
    Xk = sim(g, P, names, seed, rho_kd); nk, _ = near(Xk, L); out['kd'] = np.lexsort((-means, -nk))[:TOP]
    pos = np.array([P[k]['pos'] for k in names]); team = np.array([P[k]['team'] for k in names]); pj = g.proj.to_numpy()
    rb1 = [np.where((pos == 'RB') & (team == t))[0] for t in set(team)]; rb1 = [r[np.argmax(pj[r])] for r in rb1 if len(r)]
    ob = np.lexsort((-means, -nb))
    has_rb = np.isin(L, rb1).sum(1) == len(rb1) if len(rb1) == 2 else np.zeros(len(L), bool)
    out['rb1_list'] = ob[has_rb[ob]][:TOP]
    out['k2_list'] = ob[((pos[L] == 'K').sum(1) == 2)[ob]][:TOP]
    return out


if __name__ == '__main__':
    D = pickle.load(open('sd26.pkl', 'rb')); out = pickle.load(open('lab.pkl', 'rb')) if os.path.exists('lab.pkl') else {}
    import time; t = time.time()
    for sid, gm in D['slates'].items():
        for seed in (1, 2, 3):
            if (sid, seed) in out: continue
            out[(sid, seed)] = run(gm, seed); pickle.dump(out, open('lab.pkl.tmp', 'wb')); os.replace('lab.pkl.tmp', 'lab.pkl')
            print(gm['name'], seed, len(out[(sid, seed)]['L']), f'{time.time() - t:.0f}s', flush=True)
