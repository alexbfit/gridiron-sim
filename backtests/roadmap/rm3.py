"""RM3: bigger raw pool before the builder's k3 + 35% step. Pools per week (seed-7 sim matrix, real points):
 live   : the builder's real 400 (seeds 7/11/13)
 g400   : offline generator (roadmap/gen.py), 400, seeds 7/11/13 (generator control)
 g2000  : offline generator, 2000 single-seed run, seeds 7/11/13 (size)
 g2k400 : first 400 of the g2000 run (same run, smaller; isolates the size of the pool from the run's usage cap)
 u5     : union of 5 offline 400 runs (seeds 7/11/13/17/19, ~2000, diversity) - one per week, repeated over the 3 slots
 u3     : union of offline 400 runs 7/11/13 (~1200)
Grade: k3 sort + 35% cap, n 150 and 50; gap of best actual to 1st, top-0.1% hits over all real fields of the week."""
import os, sys, json, pickle
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
import numpy as np
C = paths.cache("weekly"); G = os.path.dirname(os.path.abspath(__file__)) + "/gen"
bars = {int(k): v for k, v in json.load(open(f"{C}/bars.json")).items()}; ex = json.load(open(f"{C}/bars_extra.json"))
fields = {W: [bars[W]] + [v for v in ex.values() if v["week"] == W] for W in bars}
def gl(W, s, n):
    f = f"{G}/gen_{W}_{s}_{n}.pkl"
    return pickle.load(open(f if os.path.exists(f) else f + ".part", "rb"))["cands"]
VS = tuple(os.environ.get("VS", "live,g400,g2k400,g2000,u3,u5").split(",")); out = {}; sizes = {}
WEEKS = tuple(int(a) for a in sys.argv[1:]) or (3, 4, 5, 6, 8, 10, 11, 12)
for W in WEEKS:
    b7 = pickle.load(open(f"{C}/pool_{W}_7.pkl", "rb")); P, M = b7["players"], b7["matrix"]; S = len(next(iter(M.values())))
    dr = lambda i: np.asarray(M[i], float) if i in M else np.full(S, P[i]["proj"])
    for s in (7, 11, 13):
        pools = {"live": [tuple(c) for c in (b7 if s == 7 else pickle.load(open(f"{C}/pool_{W}_{s}.pkl", "rb")))["cands"] if len(c) == 9],
                 "g400": gl(W, s, 400)}
        if "g2000" in VS: pools["g2000"] = gl(W, s, 2000); pools["g2k400"] = pools["g2000"][:400]
        pools["u3"] = list(dict.fromkeys(tuple(sorted(c)) for t in (7, 11, 13) for c in gl(W, t, 400)))
        pools["u5"] = list(dict.fromkeys(tuple(sorted(c)) for t in (7, 11, 13, 17, 19) for c in gl(W, t, 400)))
        for V in VS:
            cands = pools[V]; T = np.stack([sum(dr(i) for i in c) for c in cands], 1); k3 = T.mean(0) + 3 * T.std(0)
            A = np.array([sum(P[i]["act"] or 0 for i in c) for c in cands]); sizes[(W, s, V)] = len(cands)
            for N in (150, 50, "sun20"):
                NN = 50 if N == "sun20" else N
                cap, used, kept = np.ceil(.35 * NN), {}, []
                for j in np.argsort(-k3):
                    if len(kept) >= NN: break
                    if all(used.get(i, 0) < cap for i in cands[j]):
                        kept.append(j)
                        for i in cands[j]: used[i] = used.get(i, 0) + 1
                if N == "sun20": kept = kept[0:40:2]
                a = A[kept]; out[(W, s, N, V)] = (a.max() - bars[W]["first"], sum(int((a >= f["top01"]).sum()) for f in fields[W]), A.max() - bars[W]["first"])
        print(W, s, {(N, V): round(out[(W, s, N, V)][0], 1) for N in (150, 50, "sun20") for V in VS}, flush=True)
pickle.dump(out, open(os.path.dirname(os.path.abspath(__file__)) + "/rm3.pkl", "wb"))
for N in (150, 50, "sun20"):
    for V in VS:
        r = []
        for lab, ws in (("tune", (3, 4, 5, 6)), ("hold", (8, 10, 11, 12))):
            ws = [w for w in ws if w in WEEKS]
            if not ws: continue
            m = [np.mean([out[(W, s, N, V)][0] for W in ws]) for s in (7, 11, 13)]; t = sum(out[(W, s, N, V)][1] for W in ws for s in (7, 11, 13))
            pb = np.mean([out[(W, s, N, V)][2] for W in ws for s in (7, 11, 13)])
            dw = np.array([np.mean([out[(W, s, N, V)][0] - out[(W, s, N, "live")][0] for s in (7, 11, 13)]) for W in ws])
            r.append(f"{lab} {np.mean(m):+.1f}+/-{np.std(m):.1f} paired {dw.mean():+.1f} (wks+ {int((dw > 1e-9).sum())}/{len(ws)}) top01 {t:2} poolbest {pb:+.1f}")
        print(f"n {N!s:5} {V:6} size {np.mean([sizes[k] for k in sizes if k[2] == V]):6.0f} | " + " | ".join(r))
