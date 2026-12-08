"""T3-39 diagnostic: what does the climb swap in? For each climbed lineup vs its parent (T3-18 cache, 2026 lab; T3-37
pools on synthetic weeks so far): players swapped out vs in - projection, sim sd / projection (cv), salary, position,
projection rank at position, actual - projection. Shows whether the climb buys sim variance that reality doesn't pay."""
import os, sys, pickle, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import *  # noqa
def diag(pairs, P, M, tag):
    rk = {}
    for p_ in ("QB", "RB", "WR", "TE", "DST"):
        for r, i in enumerate(sorted([i for i in P if P[i]["pos"] == p_], key=lambda i: -P[i]["proj"])): rk[i] = r + 1
    o, n = collections.defaultdict(list), collections.defaultdict(list)
    for par, ch in pairs:
        for side, S_ in ((o, set(par) - set(ch)), (n, set(ch) - set(par))):
            for i in S_:
                x = np.asarray(M[i], float) if i in M else np.full(10, P[i]["proj"])
                side["proj"].append(P[i]["proj"]); side["cv"].append(x.std() / max(x.mean(), .5)); side["sal"].append(P[i]["salary"]); side["rank"].append(rk[i]); side["resid"].append((P[i]["act"] or 0) - P[i]["proj"]); side["p99"].append(np.percentile(x, 99) - x.mean())
    return {k: (round(np.mean(o[k]), 2), round(np.mean(n[k]), 2)) for k in o}
import glob
res = []
PO = pickle.load(open(f"{C}/t318_pools.pkl", "rb"))
for W in TUNE + HOLD:
    b, P, M = week(W)
    # pair each climbed lineup with the live parent sharing the most players
    for s in SEEDS:
        L, H = PO[(W, s)]["L"], PO[(W, s)]["H"]; Ls = set(L); new = [c for c in H if c not in Ls]
        pairs = [(max(L, key=lambda p: len(set(p) & set(c))), c) for c in new]
        res.append(("2026", W, diag(pairs, P, M, "2026")))
for f in sorted(glob.glob(f"{C}/t337_pools_*.pkl")):
    SEASON = int(f.rsplit("_", 1)[1][:4]); data = pickle.load(open(f"{C}/synth_{SEASON}.pkl", "rb")); po = pickle.load(open(f, "rb"))
    for (wk, s), d in po.items():
        P, M = data[wk]["P"], data[wk]["M"]; Ls = set(d["L"]); new = [c for c in d["cA"] if c not in Ls]
        pairs = [(max(d["L"], key=lambda p: len(set(p) & set(c))), c) for c in new]; res.append((str(SEASON), wk, diag(pairs, P, M, str(SEASON))))
for grp in sorted({r[0] for r in res}):
    rr = [r[2] for r in res if r[0] == grp]
    print(grp, len(rr), "out -> in:", {k: (round(np.mean([x[k][0] for x in rr]), 2), round(np.mean([x[k][1] for x in rr]), 2)) for k in rr[0]})
