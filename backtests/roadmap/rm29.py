"""RM29 (Q73): next-man-up. In each pool (weeks 3-13), a 'promoted backup' is an RB/WR/TE whose same-team, same-position
teammate with a higher salary has status OUT/IR/D (salaries are set early in the week, so the backup is still priced as one)
and whose own projection is >= 5. Compare act - proj, P(act > own sim p90), ownership, and exposure in the live 400 / kept
vs other players of the same salary band. Tune 3-8, hold 9-13."""
import os, sys, pickle, numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
C = paths.cache("weekly"); rows = []
for W in range(3, 14):
    b = pickle.load(open(f"{C}/pool_{W}_7.pkl", "rb")); P, M = b["players"], b["matrix"]
    cands = [tuple(c) for c in b["cands"] if len(c) == 9]
    for i, p in P.items():
        if p["pos"] not in ("RB", "WR", "TE") or not p["proj"] or p["proj"] < 5 or p["act"] is None or i not in M: continue
        out = [q for q in P.values() if q["team"] == p["team"] and q["pos"] == p["pos"] and q["salary"] > p["salary"] and q["status"] in ("OUT", "IR", "D")
               and q["salary"] >= p["salary"] + 1000]
        d = np.asarray(M[i], float)
        rows.append((W, bool(out), p["salary"], p["act"] - p["proj"], p["act"] > np.percentile(d, 90), p["own"] or 0, np.mean([i in c for c in cands]), p["name"], p["proj"]))
X = np.array([r[:7] for r in rows], float)
for sp, ms in (("tune 3-8", X[:, 0] <= 8), ("hold 9-13", X[:, 0] >= 9), ("all", X[:, 0] > 0)):
    for lab, m0 in (("promoted", X[:, 1] == 1), ("others <= $5K", (X[:, 1] == 0) & (X[:, 2] <= 5000)), ("others all", X[:, 1] == 0)):
        m = ms & m0; n = m.sum()
        print(f"{sp:9} {lab:14} n {n:4d} resid {X[m,3].mean():+.2f}±{X[m,3].std()/np.sqrt(max(n,1)):.2f} beat p90 {X[m,4].mean():.3f} own {X[m,5].mean():5.1f}% cand {X[m,6].mean():.3f}")
print("\npromoted examples (top 12 by act - proj):")
for r in sorted([r for r in rows if r[1]], key=lambda r: -r[3])[:12]: print(f"  wk {r[0]} {r[7]} ${int(r[2])} proj {r[8]:.1f} act-proj {r[3]:+.1f} own {r[5]:.1f}% cand {r[6]:.0%}")
