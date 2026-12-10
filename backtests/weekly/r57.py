"""Round 57 (argv: seed): late swap (Alex's roadmap idea 4; the pro automates late swap onto low-owned players when behind).
Builder 150/50 (live 400, k3 + 35%). After the 1 PM games, early scores are known (real actuals). For each lineup, try
one-for-one swaps of not-yet-started (4 PM) players with same-position 4 PM players under the $50K cap, greedily, to
maximise P(early actual + late sim >= B), B = median of the week's fitted top-0.1% field bar. Field does not swap.
 none : no swap
 all  : every lineup, any replacement
 own  : only lineups behind (P(hit) below the portfolio median), replacements owned < 10%
 ownall: every lineup, replacements owned < 10%"""
import os, sys, json, pickle
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
import numpy as np
S = int(sys.argv[1]); C = paths.cache("weekly"); bars = {int(k): v for k, v in json.load(open(f"{C}/bars.json")).items()}; ex = json.load(open(f"{C}/bars_extra.json"))
fields = {W: [bars[W]] + [v for v in ex.values() if v["week"] == W] for W in bars}
VS = ("none", "all", "own", "ownall"); out = {}
for W in (3, 4, 5, 6, 8, 10, 11, 12):
    b7 = pickle.load(open(f"{C}/pool_{W}_7.pkl", "rb")); P, M, G = b7["players"], b7["matrix"], b7["games"]
    b = b7 if S == 7 else pickle.load(open(f"{C}/pool_{W}_{S}.pkl", "rb"))
    day = min(g["gameday"] for g in G.values())
    late = lambda i: (P[i]["game"] in G) and (G[P[i]["game"]]["gameday"] > day or G[P[i]["game"]]["gametime"] >= "16:00")
    B = float(np.median(np.load(f"{C}/fieldfit_{W}.npz")["fit_bar01"]))
    X = {i: np.asarray(M[i], float) for i in M}
    cands = [tuple(c) for c in b["cands"] if len(c) == 9 and all(i in M for i in c)]
    T = np.stack([sum(X[i] for i in c) for c in cands], 1); k3 = T.mean(0) + 3 * T.std(0)
    ok_ = lambda i: (P[i].get("status") or "").upper() not in ("O", "OUT", "IR") and P[i]["salary"] and P[i]["proj"] >= 0.5
    pool_late = {p: [i for i in M if ok_(i) and late(i) and P[i]["pos"] == p] for p in ("QB", "RB", "WR", "TE", "DST")}
    for N in (150, 50):
        cap, used, kept = int(np.ceil(.35 * N)), {}, []
        for j in np.argsort(-k3):
            if len(kept) >= N: break
            if all(used.get(i, 0) < cap for i in cands[j]):
                kept.append(list(cands[j]))
                for i in cands[j]: used[i] = used.get(i, 0) + 1
        def phit(lu):
            e = sum(P[i]["act"] or 0 for i in lu if not late(i)); l = sum((X[i] for i in lu if late(i)), np.zeros(len(next(iter(X.values())))))
            return float(((e + l) >= B).mean())
        base_p = np.array([phit(lu) for lu in kept]); med = np.median(base_p)
        for V in VS:
            fin = []
            for lu, p0 in zip(kept, base_p):
                lu = list(lu)
                if V == "none" or (V == "own" and p0 >= med): fin.append(lu); continue
                lim = 10 if V in ("own", "ownall") else 1e9
                for _ in range(3):
                    best, bp = None, phit(lu); sal = sum(P[i]["salary"] for i in lu)
                    for k, i in enumerate(lu):
                        if not late(i): continue
                        for r in pool_late[P[i]["pos"]]:
                            if r in lu or (P[r]["own"] or 0) >= lim or sal - P[i]["salary"] + P[r]["salary"] > 50000: continue
                            t = lu[:k] + [r] + lu[k + 1:]; q = phit(t)
                            if q > bp + 1e-9: best, bp = t, q
                    if best is None: break
                    lu = best
                fin.append(lu)
            a = np.array([sum(P[i]["act"] or 0 for i in lu) for lu in fin])
            out[(W, N, V)] = (a.max() - bars[W]["first"], sum(int((a >= f["top01"]).sum()) for f in fields[W]), a.mean())
        print(W, S, N, {V: tuple(round(float(x), 1) for x in out[(W, N, V)]) for V in VS}, flush=True)
for N in (150, 50):
    for V in VS:
        t = [out[(W, N, V)][0] for W in (3, 4, 5, 6)]; h = [out[(W, N, V)][0] for W in (8, 10, 11, 12)]
        print(f"seed {S} n {N} {V:6}: tune {np.mean(t):+.1f} | hold {np.mean(h):+.1f} | top01 tune {sum(out[(W, N, V)][1] for W in (3,4,5,6))} hold {sum(out[(W, N, V)][1] for W in (8,10,11,12))} | mean act {np.mean([out[(W, N, V)][2] for W in out and (3,4,5,6,8,10,11,12)]):.1f}")
