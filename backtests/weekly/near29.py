"""Round 29: Showdown's near ranking on classic. Candidates ranked by the number of sims where the lineup is >= f x that
sim's best candidate in the pool (f 0.90/0.93/0.95), tie-break k3; builder selection (35% cap); seeds 7/11/13."""
import os, sys, json, pickle
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
import numpy as np
C = paths.cache("weekly"); bars = {int(k): v for k, v in json.load(open(f"{C}/bars.json")).items()}
out = {}
for W in (3, 4, 5, 6, 8, 10, 11, 12, 13):
    b7 = pickle.load(open(f"{C}/pool_{W}_7.pkl", "rb")); P, M = b7["players"], b7["matrix"]
    dr = lambda i: np.asarray(M[i], np.float32) if i in M else np.full(2000, P[i]["proj"], np.float32)
    for s in ((7, 11, 13) if W != 13 else (7,)):
        b = b7 if s == 7 else pickle.load(open(f"{C}/pool_{W}_{s}.pkl", "rb"))
        pool = [c for c in b["cands"] if all(i in P for i in c)]
        A = np.array([sum(P[i]["act"] or 0 for i in c) for c in pool]); T = np.stack([sum(dr(i) for i in c) for c in pool], 1)
        k3 = T.mean(0) + 3 * T.std(0); best = T.max(1)
        orders = {"k3": np.argsort(-k3)}
        for f in (.90, .93, .95): orders[f"near{int(f * 100)}"] = np.lexsort((-k3, -(T >= f * best[:, None]).sum(0)))
        for on, o in orders.items():
            for n in (150, 50):
                cap, used, kept = int(np.ceil(.35 * n)), {}, []
                for j in o:
                    if len(kept) >= n: break
                    if all(used.get(i, 0) < cap for i in pool[j]):
                        kept.append(j)
                        for i in pool[j]: used[i] = used.get(i, 0) + 1
                a = A[kept]; out[(W, s, on, n)] = (a.max() - bars[W]["first"], int((a >= bars[W]["top01"]).sum()))
for n in (150, 50):
    for on in ("k3", "near90", "near93", "near95"):
        r = []
        for lab, ws in (("tune", (3, 4, 5, 6)), ("hold", (8, 10, 11, 12))):
            per = [np.mean([out[(W, s, on, n)][0] for W in ws]) for s in (7, 11, 13)]; t = sum(out[(W, s, on, n)][1] for W in ws for s in (7, 11, 13))
            r.append(f"{lab} {np.mean(per):+6.1f} +/- {np.std(per):.1f} (top-0.1% {t})")
        print(f"n {n:3} {on:7} " + " | ".join(r) + f" | wk13 s7 {out[(13, 7, on, n)][0]:+.1f}")
