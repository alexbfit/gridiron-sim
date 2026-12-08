"""T3-66: SaberSim calibration on every Millionaire main slate 2024-26 (backtests/fields/sabersim). Per player with a proj:
share of actuals above p50/p75/p85/p95/p99 (nominal .50/.25/.15/.05/.01), by position and projection tier, per season;
projection bias / corr by season. This is the bar our own sim has to match."""
import os, sys, csv, gzip, io, collections
import numpy as np
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "fields", "sabersim", "nfl")
idx = list(csv.DictReader(open(f"{R}/millionaire_index.csv"))); seen = set(); rows = []
for r in idx:
    d = os.path.basename(r["slate_dir"])
    if d in seen or "Main" not in d: continue
    seen.add(d); f = f"{R}/players/{d}.csv.gz"
    if not os.path.exists(f): continue
    for p in csv.DictReader(io.TextIOWrapper(gzip.open(f), encoding="utf-8")):
        if not p["proj"] or not p["actual"] or not p["p99"]: continue
        rows.append((r["date"][:4] if r["date"] < r["date"][:4] + "-07" else r["date"][:4], p["pos"] or p["roster_pos"], float(p["proj"]), float(p["actual"]), *[float(p[k]) for k in ("p25", "p50", "p75", "p85", "p95", "p99")], float(p["salary"] or 0)))
print("slates", len(seen), "player rows", len(rows), "positions", collections.Counter(r[1] for r in rows).most_common(8))
def season(date): return date
Z = rows
def rep(lab, S):
    a = np.array([r[3] for r in S]); q = np.array([r[4:10] for r in S]); pr = np.array([r[2] for r in S])
    s = " ".join(f">{k} {(a > q[:, j]).mean():.3f}" for j, k in enumerate(("p25", "p50", "p75", "p85", "p95", "p99")))
    print(f"{lab:22} n {len(S):6} bias {np.mean(a - pr):+.2f} r {np.corrcoef(a, pr)[0,1]:.3f} | {s}")
print("nominal                                       | >p25 .750 >p50 .500 >p75 .250 >p85 .150 >p95 .050 >p99 .010")
for yr in ("2024", "2025", "2026"):
    S = [r for r in Z if r[0] == yr]; rep(f"{yr} all (proj>=3)", [r for r in S if r[2] >= 3])
    for pos in ("QB", "RB", "WR", "TE", "DST"):
        rep(f"{yr} {pos}", [r for r in S if r[1] == pos and r[2] >= 3])
    for lo, hi in ((3, 8), (8, 14), (14, 40)):
        rep(f"{yr} proj {lo}-{hi}", [r for r in S if lo <= r[2] < hi and r[1] != "DST"])
