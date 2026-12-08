"""RM7: Showdown queue ideas on both real labs (12/3, 12/7), 150 entries, min-uniq 1, full 10k + 4 blocks of 2.5k sims.
 Q24: at most k captains per 6-player set (k 1 / 2), back-filled in near97 order; with and without copies <= 5.
 Q27: 'near' as an absolute band: count draws where the lineup is within d points (3 / 5 / 8) of that draw's best.
Baselines near97 and near97 cap5 (live: --rank near --max-copies 5). Report median best rank over the 5 sim sets."""
import os, sys, collections
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/showdown")
import numpy as np
import replay, rules as R
from near28 import near_multi
from multiprocessing import Pool

def pick(order, L, n=150, min_uniq=1, mask=None, per_set=None):
    picks, sets, ps = [], [], collections.Counter()
    for j in order:
        if len(picks) >= n: break
        if mask is not None and not mask[j]: continue
        key = frozenset(int(x) for x in L[j])
        if per_set and ps[key] >= per_set: continue
        s = set(int(x) for x in L[j, 1:]) | {(-1, int(L[j, 0]))}
        if min_uniq and any(len(s - t) < min_uniq for t in sets): continue
        picks.append(int(j)); sets.append(s); ps[key] += 1
    return picks

def absnear(X, L, ds, chunk=8000):
    S = X.shape[0]; best = np.full(S, -1e9, np.float32)
    for a in range(0, len(L), chunk): best = np.maximum(best, replay.lscores(X, L[a:a + chunk]).max(1))
    out = {d: np.zeros(len(L), np.int32) for d in ds}
    for a in range(0, len(L), chunk):
        T = replay.lscores(X, L[a:a + chunk])
        for d in ds: out[d][a:a + chunk] = (T >= best[:, None] - d).sum(0)
    return out

def job(arg):
    tag, lab = arg; z = R.load(tag); pl, X = replay.load_inputs(tag); X = X[:10000]
    if lab != "full": k = int(lab[1]) - 1; X = X[k * 2500:(k + 1) * 2500]
    L = z["L"]; mc = z["model_copies"]; mean = z["mean"]
    nr, _ = near_multi(X, L, fracs=(.97,)); n97 = nr[.97]; o97 = np.lexsort((-mean, -n97)); an = absnear(X, L, (3, 5, 8))
    rules = {"near97": (o97, None, None), "near97 cap5": (o97, mc <= 5, None),
             "near97 1/set": (o97, None, 1), "near97 2/set": (o97, None, 2), "near97 cap5 1/set": (o97, mc <= 5, 1), "near97 cap5 2/set": (o97, mc <= 5, 2)}
    for d in (3, 5, 8):
        od = np.lexsort((-mean, -an[d])); rules[f"abs{d}"] = (od, None, None); rules[f"abs{d} cap5"] = (od, mc <= 5, None)
    res = {}
    for on, (o, m, ps) in rules.items():
        p = np.array(pick(o, L, mask=m, per_set=ps)); r = z["rank"][p]
        same6 = len(p) - len({frozenset(int(x) for x in L[j]) for j in p})
        res[on] = (int(r.min()), int((r <= 10).sum()), int((r <= max(1, len(z["fpts"]) // 1000)).sum()), same6)
    return tag, lab, res

if __name__ == "__main__":
    jobs = [(t, l) for t in ("2026-12-03", "2026-12-07") for l in ("full", "b1", "b2", "b3", "b4")]
    with Pool(2) as pool: out = pool.map(job, jobs)
    for tag in ("2026-12-03", "2026-12-07"):
        rs = [r for t, l, r in out if t == tag]
        for on in rs[0]:
            v = np.array([r[on] for r in rs])
            print(f"{tag} {on:18} best {v[:, 0].tolist()} median {int(np.median(v[:, 0]))} | top10 {v[:, 1].sum()} top0.1% {v[:, 2].sum()} | same-6 dup picks {v[:, 3].mean():.0f}")
