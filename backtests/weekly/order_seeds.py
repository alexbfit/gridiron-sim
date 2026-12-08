"""Round 9: selection order on the LIVE candidate pools, three builder seeds (7, 11, 13), 150 and 20 entries.
Orders: k3 (live), p99, mean, near-optimal 95% (sims within 95% of the pool's best). Tune 3-6, hold 8, 10-12 (13: seed 7 only)."""
import os, sys, json, pickle
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
import numpy as np
C = paths.cache("weekly"); bars = {int(k): v for k, v in json.load(open(f"{C}/bars.json")).items()}
res = {}
for W in sorted(bars):
    base = pickle.load(open(f"{C}/pool_{W}_7.pkl", "rb")); P, M = base["players"], base["matrix"]; S0 = 2000
    dr = lambda i: np.asarray(M[i], np.float32) if i in M else np.full(S0, P[i]["proj"], np.float32)
    for sd in (7, 11, 13):
        f = f"{C}/pool_{W}_{sd}.pkl"
        if not os.path.exists(f): continue
        pool = pickle.load(open(f, "rb"))["cands"]
        A = np.array([sum(P[i]["act"] or 0 for i in lu) for lu in pool]); T = np.stack([sum(dr(i) for i in lu) for lu in pool], 1)
        best = T.max(1)
        O = {"k3": T.mean(0) + 3 * T.std(0), "p99": np.quantile(T, .99, axis=0), "mean": T.mean(0), "near95": (T >= .95 * best[:, None]).sum(0) + 1e-3 * T.mean(0)}
        for on, key in O.items():
            picks, sets = [], []
            for j in np.argsort(-key):
                s = set(pool[j])
                if any(len(s - t) < 3 for t in sets): continue
                picks.append(j); sets.append(s)
                if len(picks) >= 150: break
            for n in (150, 20):
                res[f"{W}|{sd}|{on}|{n}"] = dict(gap=float(A[picks[:n]].max() - bars[W]["first"]), top01=int((A[picks[:n]] >= bars[W]["top01"]).sum()),
                                                 top1=int((A[picks[:n]] >= bars[W]["top1"]).sum()), avg=float(A[picks[:n]].mean()))
json.dump(res, open(f"{C}/order_seeds.json", "w"))
for nm, ws in (("tune", (3, 4, 5, 6)), ("hold", (8, 10, 11, 12, 13))):
    for n in (150, 20):
        for on in ("k3", "p99", "mean", "near95"):
            v = [r for k, r in res.items() if int(k.split("|")[0]) in ws and k.endswith(f"|{on}|{n}")]
            print(f"{nm} {n:>3} {on:7} runs {len(v):>2}  gap {np.mean([x['gap'] for x in v]):+6.1f}  top0.1% {sum(x['top01'] for x in v):>2}  top1% {sum(x['top1'] for x in v):>3}  avg {np.mean([x['avg'] for x in v]):.1f}")
