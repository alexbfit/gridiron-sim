"""Field models, scored the same way as the real field in fieldbars.py (2026-12-04).

Three modelled fields per week, each reduced to "cut lines per sim draw" (top 1% and top 0.1%):
  proj   20,000 lineups from the builder's own field sampler fed our projected ownership (what a build has before lock)
  rown   the same sampler fed the week's real ownership (perfect ownership, modelled structure)
  fit    the proj field re-weighted to look like real fields. A classifier learns real entry vs sampled lineup on the
         OTHER weeks (stack size, bring-back, salary used, projection, ownership, punts ...); its odds are the weights.
  fitr   the same re-weighting applied to the rown field
Nothing from the week's results is used; `rown` and `fitr` use that week's real ownership and so are not available pre-lock.
-> cache/weekly/fieldfit_<week>.npz, fieldfit.json (how close each model is to the real field)
"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths
OUT = paths.cache('weekly')
import json, pickle, time
import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import roc_auc_score
from contest_sim import sample_field
from lib import *
from fieldbars import dense

NGEN = 20000
FEATS = ['salary', 'proj', 'own', 'logown', 'stack', 'back', 'qb_rb', 'dst_vs', 'te', 'max_team', 'max_game', 'punts', 'min_sal', 'qb_sal', 'qb_own', 'qb_proj']
ZCOLS = ['proj', 'own', 'logown', 'qb_own', 'qb_proj']        # put on the week's own scale (the sampled field's mean and sd)


def feats(lineups, P):
    X = np.zeros((len(lineups), len(FEATS)), dtype=np.float32)
    for k, ids in enumerate(lineups):
        ps = [P[i] for i in ids]; r = rules(ids, P); qb = next(p for p in ps if p['pos'] == 'QB')
        X[k] = [r['salary'], sum(p['proj'] for p in ps), sum(p['own'] for p in ps), sum(np.log(max(p['own'], 0.1)) for p in ps), r['stack'], r['back'], r['qb_rb'], r['dst_vs'],
                r['te'], r['max_team'], r['max_game'], sum(p['salary'] < 4000 for p in ps), min(p['salary'] for p in ps), qb['salary'], qb['own'], qb['proj']]
    return X


def weighted_lines(T, w, qs):
    """Per draw (column), the score at which the weight above it reaches q, for each q. T: (n, S); w sums to 1."""
    out = np.zeros((len(qs), T.shape[1]), dtype=np.float32)
    for a in range(0, T.shape[1], 200):
        Tc = T[:, a:a + 200]; o = np.argsort(-Tc, axis=0); cw = np.cumsum(w[o], axis=0)
        for j, q in enumerate(qs):
            idx = np.minimum((cw < q).sum(0), len(w) - 1); cols = np.arange(Tc.shape[1]); out[j, a:a + 200] = Tc[o[idx, cols], cols]
    return out


def gen(W):
    f = f'{OUT}/fieldgen_{W}.pkl'
    if os.path.exists(f): return pickle.load(open(f, 'rb'))
    base, pools, P, M, S, draws = load_week(W)
    real_own, _ = real_table(W, P)
    rows = [dict(site_player_id=i, position=r['pos'], team=r['team'], opponent=r['opp'], salary=r['salary']) for i, r in P.items()
            if r['proj'] > 0 and r['status'] not in ('OUT', 'IR', 'O', 'D', 'PUP', 'SUS') and (r['own'] > 0 or r['proj'] >= 3)]
    rows_r = [dict(site_player_id=i, position=r['pos'], team=r['team'], opponent=r['opp'], salary=r['salary']) for i, r in P.items() if real_own.get(i, 0) > 0]
    d = dict(proj=[list(x) for x in sample_field(rows, {i: P[i]['own'] for i in P}, 50000, NGEN, np.random.default_rng(7), max_team=4)],
             rown=[list(x) for x in sample_field(rows_r, real_own, 50000, NGEN, np.random.default_rng(7), max_team=4)])
    pickle.dump(d, open(f, 'wb')); return d


if __name__ == "__main__":
    data = {}
    for W in FIELD_WEEKS:
        t0 = time.time(); base, pools, P, M, S, draws = load_week(W); g = gen(W)
        z = np.load(f'{OUT}/fieldbars_{W}.npz')
        real = [[str(i) for i in x] for x in z['sample']]
        X = {k: feats(v, P) for k, v in dict(proj=g['proj'], rown=g['rown'], real=real).items()}
        mu, sd = X['proj'].mean(0), X['proj'].std(0) + 1e-6
        for k in X:
            for c in ZCOLS: j = FEATS.index(c); X[k][:, j] = (X[k][:, j] - mu[j]) / sd[j]
        data[W] = dict(P=P, S=S, draws=draws, g=g, X=X, z=z)
        print(W, 'sampled and featured', '%.0fs' % (time.time() - t0), flush=True)

    report = {}
    for W in FIELD_WEEKS:
        d = data[W]; others = [w for w in FIELD_WEEKS if w != W]
        Xtr = np.concatenate([data[w]['X']['real'] for w in others] + [data[w]['X']['proj'] for w in others])
        ytr = np.concatenate([np.ones(sum(len(data[w]['X']['real']) for w in others)), np.zeros(sum(len(data[w]['X']['proj']) for w in others))])
        clf = HistGradientBoostingClassifier(max_iter=200, learning_rate=0.08, max_leaf_nodes=24, l2_regularization=1.0, random_state=7).fit(Xtr, ytr)
        ids, row, D = dense(d['P'], d['draws'], d['S'])
        out, rep = {}, {}
        for tag in ('proj', 'rown'):
            L = d['g'][tag]; idx = np.array([[row[i] for i in c] for c in L], dtype=np.int32)
            T = np.concatenate([D[idx[a:a + 2000]].sum(1) for a in range(0, len(idx), 2000)])
            w0 = np.full(len(L), 1 / len(L)); b = weighted_lines(T, w0, (0.01, 0.001)); out[f'{tag}_bar1'], out[f'{tag}_bar01'] = b
            p = np.clip(clf.predict_proba(d['X'][tag])[:, 1], 1e-4, 1 - 1e-4); w = p / (1 - p); w = np.minimum(w, np.quantile(w, 0.999)); w /= w.sum()
            ft = 'fit' if tag == 'proj' else 'fitr'; b = weighted_lines(T, w, (0.01, 0.001)); out[f'{ft}_bar1'], out[f'{ft}_bar01'] = b
            # how far is the sampled field from the real one on this held-out week: 0.5 = cannot be told apart
            Xt = np.concatenate([d['X']['real'], d['X'][tag]]); yt = np.concatenate([np.ones(len(d['X']['real'])), np.zeros(len(d['X'][tag]))])
            pt = clf.predict_proba(Xt)[:, 1]
            rep[tag] = dict(auc=float(roc_auc_score(yt, pt)), ess=float(1 / (w ** 2).sum()), stack2=float((d['X'][tag][:, FEATS.index('stack')] >= 2).mean()),
                            stack2_w=float(w[d['X'][tag][:, FEATS.index('stack')] >= 2].sum()), salary=float(d['X'][tag][:, 0].mean()), salary_w=float((w * d['X'][tag][:, 0]).sum()))
        rep['real'] = dict(stack2=float((d['X']['real'][:, FEATS.index('stack')] >= 2).mean()), salary=float(d['X']['real'][:, 0].mean()), back=float((d['X']['real'][:, FEATS.index('back')] >= 1).mean()))
        for t in ('proj', 'rown', 'fit', 'fitr'):
            rep[f'{t}_lines'] = dict(top01=float(out[f'{t}_bar01'].mean()), top1=float(out[f'{t}_bar1'].mean()), r01=float(np.corrcoef(out[f'{t}_bar01'], d['z']['bar01'])[0, 1]), r1=float(np.corrcoef(out[f'{t}_bar1'], d['z']['bar1'])[0, 1]))
        rep['real_lines'] = dict(top01=float(d['z']['bar01'].mean()), top1=float(d['z']['bar1'].mean()))
        np.savez_compressed(f'{OUT}/fieldfit_{W}.npz', **out); report[W] = rep
        print(W, json.dumps({k: {a: round(b, 3) for a, b in v.items()} for k, v in rep.items()}), flush=True)
    json.dump(report, open(f'{OUT}/fieldfit.json', 'w'))
