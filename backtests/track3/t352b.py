"""T3-52b: same check on the 2026 real slates (seed-7 matrices, builder projections), weeks 3-13 with pools."""
import os, sys, csv, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import *  # noqa
R = collections.defaultdict(dict)
for row in csv.DictReader(open(os.path.join(os.path.dirname(C), "ps2026w.csv"))):
    if row["position"] == "QB" and row["season_type"] == "REG": R[row["player_display_name"]][int(row["week"])] = (float(row["rushing_yards"] or 0), float(row["attempts"] or 0))
X = []
for W in (3, 4, 5, 6, 7, 8, 9, 10, 11, 12):
    try: b, P, M = week(W)
    except Exception: continue
    for i, p in P.items():
        if p["pos"] != "QB" or p["proj"] < 10 or p["act"] is None or i not in M: continue
        h = [R[p["name"]][w][0] for w in range(W - 4, W) if w in R.get(p["name"], {}) and R[p["name"]][w][1] >= 10]
        if len(h) < 2: continue
        m = np.asarray(M[i], float); thr = max(1.5 * p["proj"], 28); X.append((np.mean(h), float(p["act"] >= thr), float((m >= thr).mean()), p["proj"], p["act"], float((m >= 30).mean()), float(p["act"] >= 30)))
Z = np.array(X); t = np.quantile(Z[:, 0], [1/3, 2/3])
for k, (lo, hi) in enumerate(((-99, t[0]), (t[0], t[1]), (t[1], 999))):
    s = (Z[:, 0] > lo) & (Z[:, 0] <= hi)
    print(f"2026 rush tercile {k} (<= {hi:.0f} yd): n {s.sum()} proj {Z[s,3].mean():.1f} act {Z[s,4].mean():.1f} boom real {Z[s,1].mean():.3f} sim {Z[s,2].mean():.3f} | 30+ real {Z[s,6].mean():.3f} sim {Z[s,5].mean():.3f}")
