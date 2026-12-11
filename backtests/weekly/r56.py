"""Round 56 (Alex's roadmap notes, 12/8): exposures that come out of the sim instead of the flat 35% cap, and a separate
portfolio step over the live 400. Live 400 per week/seed (7/11/13), seed-7 matrix, real actuals.
 c35   : builder (k3 sort + 35% cap)
 sxM   : k3 sort, per-player cap = clip(M x freq_i, 5%, 60%) of N, freq_i = share of sim draws where i is in one of the
         draw's top-5 candidates (exposure falls out of the sim), M = 1.5 / 2.5
 cover : greedy portfolio: next lineup = most sim draws newly covered (score >= that draw's fitted top-0.1% field bar),
         ties by k3; no exposure cap
 cov35 : cover with the 35% cap"""
import os, sys, json, pickle
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
import numpy as np
C = paths.cache("weekly"); bars = {int(k): v for k, v in json.load(open(f"{C}/bars.json")).items()}; ex = json.load(open(f"{C}/bars_extra.json"))
fields = {W: [bars[W]] + [v for v in ex.values() if v["week"] == W] for W in bars}
VS = ("c35", "sx1.5", "sx2.5", "cover", "cov35"); out = {}
for W in (3, 4, 5, 6, 8, 10, 11, 12):
    b7 = pickle.load(open(f"{C}/pool_{W}_7.pkl", "rb")); P, M = b7["players"], b7["matrix"]; bar = np.load(f"{C}/fieldfit_{W}.npz")["fit_bar01"]
    for s in (7, 11, 13):
        b = b7 if s == 7 else pickle.load(open(f"{C}/pool_{W}_{s}.pkl", "rb"))
        cands = [tuple(i for i in c) for c in b["cands"] if len(c) == 9 and all(i in M for i in c)]
        T = np.stack([sum(np.asarray(M[i], float) for i in c) for c in cands], 1); k3 = T.mean(0) + 3 * T.std(0)
        A = np.array([sum(P[i]["act"] or 0 for i in c) for c in cands]); D = T.shape[0]
        top5 = np.argsort(-T, 1)[:, :5]; freq = {}
        for row in top5:
            for i in set(x for j in row for x in cands[j]): freq[i] = freq.get(i, 0) + 1
        hit = T >= bar[:D, None]
        for N in (150, 50):
            for V in VS:
                if V.startswith("sx"): m = float(V[2:]); cap = {i: np.ceil(np.clip(m * freq.get(i, 0) / D, .05, .60) * N) for c in cands for i in c}
                else: cap = {i: (np.ceil(.35 * N) if V in ("c35", "cov35") else 1e9) for c in cands for i in c}
                used, kept = {}, []
                if V.startswith("cov"):
                    cov = np.zeros(D, bool); left = set(range(len(cands)))
                    while len(kept) < N and left:
                        ok = [j for j in left if all(used.get(i, 0) < cap[i] for i in cands[j])]
                        if not ok: break
                        g = np.array([(hit[:, j] & ~cov).sum() for j in ok]) + 1e-4 * k3[ok] / k3.max(); j = ok[int(np.argmax(g))]
                        kept.append(j); left.discard(j); cov |= hit[:, j]
                        for i in cands[j]: used[i] = used.get(i, 0) + 1
                else:
                    for j in np.argsort(-k3):
                        if len(kept) >= N: break
                        if all(used.get(i, 0) < cap[i] for i in cands[j]):
                            kept.append(j)
                            for i in cands[j]: used[i] = used.get(i, 0) + 1
                a = A[kept]; out[(W, s, N, V)] = (a.max() - bars[W]["first"], sum(int((a >= f["top01"]).sum()) for f in fields[W]), len(kept))
        print(W, s, {(N, V): round(out[(W, s, N, V)][0], 1) for N in (150, 50) for V in VS}, flush=True)
for N in (150, 50):
    for V in VS:
        r = []
        for lab, ws in (("tune", (3, 4, 5, 6)), ("hold", (8, 10, 11, 12))):
            m = [np.mean([out[(W, s, N, V)][0] for W in ws]) for s in (7, 11, 13)]; t = sum(out[(W, s, N, V)][1] for W in ws for s in (7, 11, 13))
            r.append(f"{lab} {np.mean(m):+.1f}+/-{np.std(m):.1f} top01 {t}")
        print(f"n {N:3} {V:6} " + " | ".join(r) + f" | kept min {min(out[(W, s, N, V)][2] for W in (3,4,5,6,8,10,11,12) for s in (7,11,13))}")
