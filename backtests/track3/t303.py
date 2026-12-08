"""T3-03: learn what top-1% lineups look like from the real fields, then rank our live 400 with it.
Training rows: every real entry in the top 1% of a week's Play-Action field + 30K random entries (weighted back to the
field). Features are pre-lock only: salary, projection, our projected ownership (sum, log-product, QB), stack/bring-back
shape, punts, QB salary/proj, plus the sim's mean / sd / k3 of the lineup total (200-draw subset), projection and
ownership z-scored on the week's modelled pre-lock field (fieldgen). Model: gradient boosting, P(top 1%).
Tune weeks scored leave-one-week-out inside 3-6; hold weeks scored by a model trained on all of 3-6.
 c35   live 400, k3 + 35%
 ml    model score + 35%
 mlk3  average of the k3 rank and the model rank + 35%"""
import os, sys, pickle, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import *  # noqa
from lib import field_lineups, rules
from sklearn.ensemble import HistGradientBoostingClassifier
from scipy.stats import rankdata
SUB = np.arange(0, 2000, 10)
def feats(L, P, M, S, mu, sd):
    X = np.zeros((len(L), 19), np.float32)
    for k, ids in enumerate(L):
        ps = [P[i] for i in ids]; r = rules(list(ids), P); qb = next(p for p in ps if p["pos"] == "QB")
        t = sum((np.asarray(M[i], np.float32)[SUB] if i in M else np.full(len(SUB), P[i]["proj"], np.float32)) for i in ids)
        X[k] = [r["salary"], sum(p["proj"] for p in ps), sum(p["own"] for p in ps), sum(np.log(max(p["own"], .1)) for p in ps), r["stack"], r["back"],
                r["qb_rb"], r["dst_vs"], r["te"], r["max_team"], r["max_game"], sum(p["salary"] < 4000 for p in ps), min(p["salary"] for p in ps),
                qb["salary"], qb["own"], qb["proj"], t.mean(), t.std(), t.mean() + 3 * t.std()]
    for j in (1, 2, 3, 14, 15, 16, 17, 18): X[:, j] = (X[:, j] - mu[j]) / sd[j]
    return X
D = {}
for W in TUNE + HOLD:
    t0 = time.time(); b, P, M = week(W); S = 2000
    G = pickle.load(open(f"{C}/fieldgen_{W}.pkl", "rb"))["proj"][:5000]
    Xg = feats([tuple(map(str, g)) for g in G], P, M, S, np.zeros(19), np.ones(19)); mu, sd = Xg.mean(0), Xg.std(0) + 1e-6
    fl = field_lineups(W, P); n = len(fl); top1 = BARS[W]["top1"]
    hi = [x for x in fl if x[1] >= top1]; rng = np.random.default_rng(W); lo_idx = rng.choice(n, min(30000, n), replace=False)
    lo = [fl[i] for i in lo_idx if fl[i][1] < top1]
    rows = hi + lo; y = np.array([1] * len(hi) + [0] * len(lo)); w = np.array([1.0] * len(hi) + [(n - len(hi)) / max(len(lo), 1) / 50] * len(lo))
    X = feats([tuple(r[0]) for r in rows], P, M, S, mu, sd)
    LS = {s: live(W, s, M) for s in SEEDS}; XL = {s: feats(LS[s], P, M, S, mu, sd) for s in SEEDS}
    D[W] = dict(X=X, y=y, w=w, P=P, M=M, LS=LS, XL=XL)
    print(W, "field", n, "top1", len(hi), f"{time.time()-t0:.0f}s", flush=True)
def model(ws):
    X = np.concatenate([D[w]["X"] for w in ws]); y = np.concatenate([D[w]["y"] for w in ws]); wt = np.concatenate([D[w]["w"] for w in ws])
    return HistGradientBoostingClassifier(max_iter=200, learning_rate=0.06, max_leaf_nodes=16, l2_regularization=1.0, random_state=7).fit(X, y, sample_weight=wt)
VS = ("c35", "ml", "mlk3"); out = {}; full = model(TUNE)
for W in TUNE + HOLD:
    m = model([w for w in TUNE if w != W]) if W in TUNE else full
    for s in SEEDS:
        L = D[W]["LS"][s]; M = D[W]["M"]; T = tot(L, M); k3 = T.mean(0) + 3 * T.std(0); A = act(L, D[W]["P"])
        p = m.predict_proba(D[W]["XL"][s])[:, 1]; mix = rankdata(k3) + rankdata(p)
        for N in (150, 50):
            for V, sc in dict(c35=k3, ml=p + 1e-9 * k3, mlk3=mix + 1e-9 * k3).items(): out[(W, s, N, V)] = grade(W, A[select(L, sc, N)])
    print(W, {V: round(np.mean([out[(W, s, 150, V)][0] for s in SEEDS]), 1) for V in VS}, flush=True)
pickle.dump(out, open(f"{C}/t303.pkl", "wb")); summary(out, VS)
