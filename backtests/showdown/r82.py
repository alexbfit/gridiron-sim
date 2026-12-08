"""Round 82 (queue Q35): kicker and DST calibration on the R80 set: real residual correlations (actual - projection) for
K-own QB, K-own WR1, K-opp QB, DST-opp QB, DST-opp RB1, DST-own RB1, K-own DST, vs the assumed copula values; and
the K/DST marginals (actual mean / projection, sd / mean, share below 0, share above 2x projection) vs the sim's."""
import os, sys, pickle, collections
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
import numpy as np
rows = collections.defaultdict(list); marg = collections.defaultdict(list)
for season in (2024, 2025):
    G = pickle.load(open(os.path.join(paths.cache("showdown"), f"props_synthk_{season}.pkl"), "rb"))
    for g, v in G.items():
        pl, X = v["pl"], v["X"]; res = [p["act"] - p["proj"] for p in pl]
        def first(team, pos, own=True):
            ks = [k for k, p in enumerate(pl) if (p["team"] == team) == own and p["pos"] == pos]; return ks[0] if ks else None
        for k, p in enumerate(pl):
            if p["pos"] in ("K", "DST"):
                marg[p["pos"]].append((p["act"], p["proj"], X[:, k]))
                t = p["team"]
                for nm, pos, own in (("own QB", "QB", True), ("own WR1", "WR", True), ("opp QB", "QB", False), ("opp RB1", "RB", False), ("own RB1", "RB", True), ("own DST" if p["pos"] == "K" else "own K", "DST" if p["pos"] == "K" else "K", True)):
                    j = first(t, pos, own)
                    if j is not None: rows[(p["pos"], nm)].append((res[k], res[j], np.corrcoef(X[:, k], X[:, j])[0, 1]))
for k, v in sorted(rows.items()):
    a = np.array(v); r = np.corrcoef(a[:, 0], a[:, 1])[0, 1]; se = 1 / np.sqrt(len(a))
    print(f"{k[0]:3}-{k[1]:8} n {len(a):4} real {r:+.3f} (+/- {1.64 * se:.3f}) sim {a[:, 2].mean():+.3f}")
for pos, v in marg.items():
    act = np.array([x[0] for x in v]); pj = np.array([x[1] for x in v]); sims = np.stack([x[2] for x in v])
    print(f"{pos}: actual/proj {act.mean() / pj.mean():.2f} | sd/mean real {act.std() / act.mean():.2f} sim {np.mean(sims.std(1) / sims.mean(1)):.2f} | <0 real {np.mean(act < 0):.3f} sim {np.mean(sims < 0):.3f} | >2x proj real {np.mean(act > 2 * pj):.3f} sim {np.mean(sims > 2 * pj[:, None]):.3f} | PIT p90 exceed real {np.mean(act > np.percentile(sims, 90, axis=1)):.3f}")
