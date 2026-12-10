"""Round 59b (pairs of seeds, ~800 candidates, 3 samples). Round 59: bigger raw pool before the builder's k3 + 35% step. Union of the live candidates from seeds 7, 11, 13
(about 1,200 per week) vs each seed's own 400. Seed-7 matrix, real actuals, weeks 3-12."""
import os, sys, json, pickle
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
import numpy as np
C = paths.cache("weekly"); bars = {int(k): v for k, v in json.load(open(f"{C}/bars.json")).items()}; ex = json.load(open(f"{C}/bars_extra.json"))
fields = {W: [bars[W]] + [v for v in ex.values() if v["week"] == W] for W in bars}; out = {}
def sel(cands, X, N):
    T = np.stack([sum(X[i] for i in c) for c in cands], 1); k3 = T.mean(0) + 3 * T.std(0); cap, used, kept = int(np.ceil(.35 * N)), {}, []
    for j in np.argsort(-k3):
        if len(kept) >= N: break
        if all(used.get(i, 0) < cap for i in cands[j]):
            kept.append(cands[j])
            for i in cands[j]: used[i] = used.get(i, 0) + 1
    return kept
for W in (3, 4, 5, 6, 8, 10, 11, 12):
    bs = {s: pickle.load(open(f"{C}/pool_{W}_{s}.pkl", "rb")) for s in (7, 11, 13)}; P, M = bs[7]["players"], bs[7]["matrix"]; X = {i: np.asarray(M[i], float) for i in M}
    cs = {s: [tuple(sorted(c)) for c in bs[s]["cands"] if len(c) == 9 and all(i in M for i in c)] for s in bs}
    union = sorted(set().union(*cs.values()))
    for N in (150, 50):
        for lab, cc in [(f"p{a}{b}", sorted(set(cs[a]) | set(cs[b]))) for a, b in ((7, 11), (7, 13), (11, 13))]:
            a = np.array([sum(P[i]["act"] or 0 for i in c) for c in sel(cc, X, N)]); out[(W, N, lab)] = (a.max() - bars[W]["first"], sum(int((a >= f["top01"]).sum()) for f in fields[W]))
        pa = max(sum(P[i]["act"] or 0 for i in c) for c in union); out[(W, "poolbest")] = pa - bars[W]["first"]
    print(W, len(union), {k[1:]: round(v[0], 1) for k, v in out.items() if k[0] == W and k[1] != "poolbest"}, "union pool best", round(out[(W, 'poolbest')], 1), flush=True)
for N in (150, 50):
    for lab in ("p711", "p713", "p1113"):
        print(f"n {N} {lab:5}: tune {np.mean([out[(W, N, lab)][0] for W in (3,4,5,6)]):+.1f} | hold {np.mean([out[(W, N, lab)][0] for W in (8,10,11,12)]):+.1f} | top01 tune {sum(out[(W, N, lab)][1] for W in (3,4,5,6))} hold {sum(out[(W, N, lab)][1] for W in (8,10,11,12))}")
