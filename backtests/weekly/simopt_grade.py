"""Grade the sim-optimal pools (simopt.py) against the real Play-Action fields at 150 and 20 entries."""
import os, sys, json, pickle
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
import numpy as np
C = paths.cache("weekly")
bars = {int(k): v for k, v in json.load(open(f"{C}/bars.json")).items()}
res = {}
def pick(order, Ls, n, min_uniq=3, max_exp=None):
    out, sets = [], []
    for j in order:
        if len(out) >= n: break
        s = set(Ls[j])
        if any(len(s - t) < min_uniq for t in sets): continue
        out.append(j); sets.append(s)
    return out
for W in sorted(bars):
    b = pickle.load(open(f"{C}/pool_{W}_7.pkl", "rb")); P, M = b["players"], b["matrix"]
    so = json.load(open(f"{C}/simopt_{W}.json"))["lineups"]
    S0 = len(next(iter(M.values())))
    dr = lambda i: np.asarray(M[i], np.float32) if i in M else np.full(S0, P[i]["proj"], np.float32)
    def T(lus): return np.stack([sum(dr(i) for i in lu) for lu in lus], 1)
    act = lambda lu: sum(P[i]["act"] or 0 for i in lu)
    B = bars[W]; first, top01 = B["first"], B["top01"]
    TS = T(so); S = TS.shape[0]
    dbest = TS[np.arange(S), np.arange(S)] if TS.shape[1] == S else TS.max(1)   # draw d's own optimum
    near = (TS >= 0.95 * dbest[:, None]).sum(0)
    mean = TS.mean(0); k3 = mean + 3 * TS.std(0); p99 = np.quantile(TS, .99, axis=0)
    A = np.array([act(lu) for lu in so])
    cand = b["cands"]; Ac = np.array([act(c) for c in cand]); Tc = T(cand); k3c = Tc.mean(0) + 3 * Tc.std(0)
    r = dict(first=first, top01=top01, pool_best=float(A.max()), pool_ge_first=int((A >= first - 0.01).sum()), pool_ge_top01=int((A >= top01).sum()),
             live400_best=float(Ac.max()), live400_ge_first=int((Ac >= first - 0.01).sum()))
    for n in (150, 20):
        for name, key in (("k3", k3), ("p99", p99), ("mean", mean), ("near95", near + 1e-3 * k3)):
            p = pick(np.argsort(-key), so, n)
            r[f"{name}@{n}"] = dict(best=float(A[p].max()), win=int((A[p] >= first - 0.01).any()), top01=int((A[p] >= top01).sum()))
        p = pick(np.argsort(-k3c), cand, n)
        r[f"live400 k3@{n}"] = dict(best=float(Ac[p].max()), win=int((Ac[p] >= first - 0.01).any()), top01=int((Ac[p] >= top01).sum()))
    res[W] = r
    print(W, {k: (v if not isinstance(v, dict) else (round(v['best'], 1), v['win'], v['top01'])) for k, v in r.items()}, flush=True)
json.dump(res, open(f"{C}/simopt_grade.json", "w"), indent=1)
