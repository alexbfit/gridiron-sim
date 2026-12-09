"""RM32 (Q111): teams starting a non-primary QB (most attempts that week != the team's most frequent starter in prior weeks;
player_game_stats 2026 -> bqb_2026.txt). Pool weeks 3-13 (builder blend proj): pass-catchers' and the QB's act - proj vs
normal team-games; 'first' = the starter changed from the week before. Quick lab check if the bias is > 1 point."""
import os, sys, pickle, numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
C = paths.cache("weekly"); D = os.path.dirname(os.path.abspath(__file__))
B = {}
for r in open(f"{D}/bqb_2026.txt").read().strip().split(";"):
    w, t, n = r.split("|"); B[(int(w), t)] = n
first = {k for k in B if B.get((k[0] - 1, k[1])) != B[k]}
rows = []
for W in range(3, 14):
    P = pickle.load(open(f"{C}/pool_{W}_7.pkl", "rb"))["players"]
    for p in P.values():
        if p["pos"] not in ("QB", "WR", "TE", "RB") or not p["proj"] or p["proj"] < 4 or p["act"] is None: continue
        k = (W, p["team"]); grp = ("first" if k in first else "cont") if k in B else "normal"
        if p["pos"] == "QB" and k in B and p["name"].split()[-1] not in B[k]: continue   # benched primary listed in pool
        rows.append((p["pos"], grp, p["act"] - p["proj"], p["proj"], p["own"] or 0))
import collections
for pos in ("QB", "WR", "TE", "RB"):
    for grp in ("normal", "first", "cont"):
        x = np.array([(r[2], r[3], r[4]) for r in rows if r[0] == pos and r[1] == grp])
        if len(x): print(f"{pos:3} {grp:6} n {len(x):4d} proj {x[:,1].mean():5.2f} resid {x[:,0].mean():+.2f} ± {x[:,0].std()/np.sqrt(len(x)):.2f}  own {x[:,2].mean():4.1f}%")
print(f"team-weeks: backup {len(B)} (first start {len(first)})")
