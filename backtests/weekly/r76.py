"""Round 76 (queue Q34): real same-game residual correlations at scale, 2024-25, vs the sims.
Residual = actual DK points - props-implied projection (R74 build, all players with props). Pair types inside a game:
QB-WR1, QB-WR2, QB-TE1, QB-RB1, RB1-WR1 same team, WR1-WR2 same team, QB-oppQB, QB-oppWR1, RB1-oppWR1, RB1-oppRB1.
Compared with (a) the R74 copula sims and (b) the 2026 seed-7 sim matrices (same pair types, weeks 3-13)."""
import os, sys, pickle, collections
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
import numpy as np
def roles(pl):
    r = {}
    for t in sorted({p["team"] for p in pl}):
        for pos in ("QB", "RB", "WR", "TE"):
            ks = sorted([k for k, p in enumerate(pl) if p["team"] == t and p["pos"] == pos], key=lambda k: -pl[k]["proj"])
            for i, k in enumerate(ks[:2]): r[(t, f"{pos}{i + 1}")] = k
    return r
PAIRS = [("QB1", "WR1", 0), ("QB1", "WR2", 0), ("QB1", "TE1", 0), ("QB1", "RB1", 0), ("RB1", "WR1", 0), ("WR1", "WR2", 0),
         ("QB1", "QB1", 1), ("QB1", "WR1", 1), ("RB1", "WR1", 1), ("RB1", "RB1", 1)]
def pairs(pl, get):
    r = roles(pl); ts = sorted({p["team"] for p in pl}); out = []
    for a, b, opp in PAIRS:
        for i, t in enumerate(ts):
            u = ts[1 - i] if opp else t
            if (t, a) in r and (u, b) in r and r[(t, a)] != r[(u, b)]:
                if opp and a == b and i == 1: continue
                out.append(((a, b, opp), get(r[(t, a)], r[(u, b)])))
    return out
real, simA = collections.defaultdict(list), collections.defaultdict(list)
for season in (2024, 2025):
    G = pickle.load(open(os.path.join(paths.cache("showdown"), f"props_synth_{season}.pkl"), "rb"))
    for g, v in G.items():
        pl, X = v["pl"], v["X"]; res = np.array([p["act"] - 1.08 * p["proj"] for p in pl])
        for k, (i, j) in pairs(pl, lambda i, j: (i, j)): real[k].append((res[i], res[j])); simA[k].append(np.corrcoef(X[:, i], X[:, j])[0, 1])
simB = collections.defaultdict(list); C = paths.cache("weekly")
for W in (3, 4, 5, 6, 8, 10, 11, 12, 13):
    b = pickle.load(open(f"{C}/pool_{W}_7.pkl", "rb")); P, M = b["players"], b["matrix"]
    byg = collections.defaultdict(list)
    for i in M:
        if P[i]["pos"] in ("QB", "RB", "WR", "TE") and P[i]["proj"] >= 4: byg[P[i]["game"]].append(i)
    for g, ids in byg.items():
        pl = [dict(team=P[i]["team"], pos=P[i]["pos"], proj=P[i]["proj"]) for i in ids]
        for k, (i, j) in pairs(pl, lambda i, j: (i, j)): simB[k].append(np.corrcoef(np.asarray(M[ids[i]], float), np.asarray(M[ids[j]], float))[0, 1])
rng = np.random.default_rng(76)
print(f"{'pair':16} {'n':>5} {'real':>6} {'90% CI':>15} {'R74 sim':>8} {'2026 sim':>9}")
for k in PAIRS:
    x = np.array(real[k]); r = np.corrcoef(x[:, 0], x[:, 1])[0, 1]
    bs = [np.corrcoef(*x[rng.integers(0, len(x), len(x))].T)[0, 1] for _ in range(1000)]; lo, hi = np.percentile(bs, [5, 95])
    nm = f"{k[0]}-{'opp' if k[2] else ''}{k[1]}"
    print(f"{nm:16} {len(x):5} {r:+.3f} [{lo:+.3f},{hi:+.3f}] {np.mean(simA[k]):+8.3f} {np.mean(simB[k]) if simB[k] else float('nan'):+9.3f}")
