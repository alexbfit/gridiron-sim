"""T3-16 = T3-15 with relaxed rules in the climb (argv: te2 = TE up to 2 so TE can FLEX; qbrb = QB + own RB allowed).
T3-15: T3-13 split-draw check (optimizer's curse). Climb k3 on draws 0-999 only, then select on draws 1000-1999 (hc)
and, for comparison, on all 2000 (hcx). c35 selects on draws 1000-1999 too. Climbs every live candidate (400), not 120.
Original T3-13 doc: optimise k3 directly. The builder makes candidates by MILP on draws/projections and only then sorts by k3, so
its candidates are not k3-optimal. Hill-climb the top 120 live candidates: best single-player swap (same position, salary
<= 50K, builder stacking rules, TE 1) that raises k3 on the seed-7 matrix, repeat until no gain (max 6). Pool = live 400 +
climbed lineups; k3 + 35%. Also 'hc_only' = climbed lineups alone."""
import os, sys, pickle, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import *  # noqa
from lib import rules
MODE = sys.argv[1]
def okr(cc, P):
    import collections; c = collections.Counter(P[i]["pos"] for i in cc)
    if not (2 <= c["RB"] <= 3 and 3 <= c["WR"] <= 4 and 1 <= c["TE"] <= 2 and c["RB"] + c["WR"] + c["TE"] == 7): return False
    r = rules(cc, P)
    return r["stack"] >= 2 and r["back"] >= 1 and r["dst_vs"] == 0 and r["max_team"] <= 4 and (r["te"] <= (2 if MODE == "te2" else 1)) and (r["qb_rb"] == 0 or MODE == "qbrb")
def k3v(t): return t.mean() + 3 * t.std()
VS = ("c35", "hc", "hc_only", "hcx"); out = {}; gain = []
for W in TUNE + HOLD:
    b, P, M = week(W)
    ok_ids = [i for i in M if (P[i].get("status") or "").upper() not in ("O", "OUT", "IR") and P[i]["salary"] and P[i]["proj"] >= 0.5]
    D = {i: np.asarray(M[i], np.float64)[:1000] for i in ok_ids}; bypos = {}
    for i in ok_ids: bypos.setdefault(P[i]["pos"], []).append(i)
    for s in SEEDS:
        t0 = time.time(); L = live(W, s, M); Tf = tot(L, M); T = Tf[:1000]; Tb = Tf[1000:]; k3 = T.mean(0) + 3 * T.std(0); k3b = Tb.mean(0) + 3 * Tb.std(0); A = act(L, P); climbed = set()
        for j in np.argsort(-k3):
            c = list(L[j]); t = T[:, j].copy(); cur = k3v(t); start = cur
            for it in range(6):
                best = (cur, None)
                sal = sum(P[i]["salary"] for i in c)
                for k, i in enumerate(c):
                    for r in (bypos.get(P[i]["pos"], []) + (bypos["TE"] if MODE == "te2" and P[i]["pos"] in ("RB", "WR") else []) + ((bypos["RB"] + bypos["WR"]) if MODE == "te2" and P[i]["pos"] == "TE" else [])):
                        if r in c or sal - P[i]["salary"] + P[r]["salary"] > 50000: continue
                        v = k3v(t - D.get(i, np.full(1000, P[i]["proj"])) + D[r])
                        if v > best[0] + 1e-6:
                            cc = c[:k] + [r] + c[k + 1:]
                            if okr(cc, P): best = (v, (k, r))
                if best[1] is None: break
                k, r = best[1]; t = t - D.get(c[k], np.full(1000, P[c[k]]["proj"])) + D[r]; c[k] = r; cur = best[0]
            gain.append(cur - start); climbed.add(tuple(sorted(c)))
        Hc = [x for x in climbed if x not in set(tuple(sorted(y)) for y in L)]; U = L + Hc
        TU = tot(U, M); kX = TU.mean(0) + 3 * TU.std(0); TU = TU[1000:]; kU = TU.mean(0) + 3 * TU.std(0); AU = act(U, P)
        TH = tot(list(climbed), M)[1000:]; kH = TH.mean(0) + 3 * TH.std(0); AH = act(list(climbed), P)
        for N in (150, 50):
            out[(W, s, N, "c35")] = grade(W, A[select(L, k3b, N)]); out[(W, s, N, "hcx")] = grade(W, AU[select(U, kX, N)]); out[(W, s, N, "hc")] = grade(W, AU[select(U, kU, N)])
            out[(W, s, N, "hc_only")] = grade(W, AH[select(list(climbed), kH, N)])
        print(W, s, "new", len(Hc), "k3 gain mean", round(np.mean(gain[-len(L):]), 1), {V: round(out[(W, s, 150, V)][0], 1) for V in VS}, f"{time.time()-t0:.0f}s", flush=True)
pickle.dump(out, open(f"{C}/t316_{MODE}.pkl", "wb")); summary(out, VS)
