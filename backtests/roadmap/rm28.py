"""RM28 (Q72): usage trend (offense snap% last 2 weeks minus prior 4, player_snaps -> snaps_delta_2026.csv) as a boom signal.
Pool players RB/WR/TE with proj >= 3, weeks 4-13; act - proj and P(act > own sim p90) by delta quintile (cut on tune 4-8), hold 9-13.
Also the low-owned (< 5%) subgroup, the 'one-off' case."""
import os, sys, csv, re, pickle, numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
C = paths.cache("weekly"); D = os.path.dirname(os.path.abspath(__file__))
nm = lambda s: re.sub(r"[^a-z]", "", re.sub(r"\b(jr|sr|ii|iii|iv)\b\.?", "", s.lower()))
S = {(nm(r["name"]), int(r["week"])): (float(r["d_snap"]), float(r["l2"])) for r in csv.DictReader(open(f"{D}/snaps_delta_2026.csv"))}
rows, miss = [], 0
for W in range(4, 14):
    b = pickle.load(open(f"{C}/pool_{W}_7.pkl", "rb")); P, M = b["players"], b["matrix"]
    for i, p in P.items():
        if p["pos"] not in ("RB", "WR", "TE") or not p["proj"] or p["proj"] < 3 or p["act"] is None or i not in M: continue
        k = (nm(p["name"]), W)
        if k not in S: miss += 1; continue
        d = np.asarray(M[i], float); rows.append((W, S[k][0], p["act"] - p["proj"], p["act"] > np.percentile(d, 90), p["own"] or 0, p["proj"]))
X = np.array(rows, float); print(f"matched {len(X)}, unmatched {miss}")
tu, ho = X[:, 0] <= 8, X[:, 0] >= 9
q = np.quantile(X[tu, 1], [.2, .4, .6, .8])
for lab, m0 in (("all", np.ones(len(X), bool)), ("own<5%", X[:, 4] < 5)):
    print(f"\n{lab}")
    for sp, ms in (("tune 4-8", tu), ("hold 9-13", ho)):
        out = []
        for k in range(5):
            lo = -9 if k == 0 else q[k - 1]; hi = 9 if k == 4 else q[k]; m = ms & m0 & (X[:, 1] > lo) & (X[:, 1] <= hi)
            out.append(f"Q{k+1} n{m.sum():4d} r {X[m,2].mean():+.2f}±{X[m,2].std()/np.sqrt(max(m.sum(),1)):.2f} p90 {X[m,3].mean():.3f}")
        print(f"  {sp}: " + " | ".join(out))
    for sp, ms in (("tune", tu), ("hold", ho)):
        m = ms & m0; print(f"  {sp} corr(d_snap, resid) {np.corrcoef(X[m,1], X[m,2])[0,1]:+.3f}  corr(d_snap, beat p90) {np.corrcoef(X[m,1], X[m,3])[0,1]:+.3f}")
print(f"\nquintile cuts (tune) {np.round(q,3)}")
