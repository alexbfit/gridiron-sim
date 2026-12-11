"""Round 50: player-sim calibration. PIT of actual vs each player's seed-7 sim draws, and exceedance of sim p95/p99,
by position x projection tier (rank within position: 1-12, 13-36, 37+) and ownership tier. Weeks 3-13."""
import os, sys, pickle, collections
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
import numpy as np
C = paths.cache("weekly"); rows = collections.defaultdict(list)
for W in (3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13):
    f = f"{C}/pool_{W}_7.pkl"
    if not os.path.exists(f): continue
    b = pickle.load(open(f, "rb")); P, M = b["players"], b["matrix"]
    for pos in ("QB", "RB", "WR", "TE", "DST"):
        ids = sorted([i for i in M if P[i]["pos"] == pos and P[i].get("act") is not None and P[i]["proj"] >= 1], key=lambda i: -P[i]["proj"])
        for r, i in enumerate(ids):
            x = np.asarray(M[i], np.float32); a = P[i]["act"]
            tier = "1-12" if r < 12 else ("13-36" if r < 36 else "37+"); ot = "own<2" if (P[i]["own"] or 0) < 2 else ("own2-10" if P[i]["own"] < 10 else "own10+")
            v = ((x < a).mean(), a >= np.percentile(x, 95), a >= np.percentile(x, 99), a - x.mean(), x.std())
            for k in ((pos, tier), ("ALL", tier), ("ALL", ot), (pos, "all")): rows[k].append(v)
print(f"{'group':18} {'n':>5} {'PIT mean':>8} {'>=p95':>6} {'>=p99':>6} {'bias':>6} {'sim sd':>6}  (calibrated: PIT .50, p95 5%, p99 1%)")
for k in sorted(rows):
    v = np.array(rows[k], float); print(f"{k[0] + ' ' + k[1]:18} {len(v):5} {v[:, 0].mean():8.2f} {v[:, 1].mean():6.1%} {v[:, 2].mean():6.1%} {v[:, 3].mean():+6.2f} {v[:, 4].mean():6.2f}")
for k in sorted(rows):
    v = np.array(rows[k], float); h = np.histogram(v[:, 0], bins=10, range=(0, 1))[0]
    if k[1] in ("1-12", "13-36", "37+") and k[0] == "ALL": print(k, "PIT deciles", (h / h.sum()).round(3).tolist())
