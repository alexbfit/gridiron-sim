"""T3-52 (Q102): are rushing QBs a boom category once projection is controlled? Synthetic 2024 / 2025 QBs (7am props
projections). Feature: prior-4-week mean rushing yards (nflverse; prior season's last weeks for wk 1-4 -> use available
weeks only, need >= 2). Boom = DK >= 1.5 x proj and >= 28. Logit boom ~ log proj + rush4; fit 2024, score 2025 (AUC / log
loss vs proj-only). Also: does the synthv sim already give rushing QBs a fatter tail (sim P(boom) by rush tercile)?"""
import os, sys, pickle, csv, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import *  # noqa
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score, log_loss
def rush(yr):
    r = collections.defaultdict(dict)
    for row in csv.DictReader(open(os.path.join(os.path.dirname(C), f"ps{yr}w.csv"))):
        if row["position"] == "QB" and row["season_type"] == "REG": r[row["player_display_name"]][int(row["week"])] = (float(row["rushing_yards"] or 0), float(row["attempts"] or 0))
    return r
def rows(yr):
    d = pickle.load(open(f"{C}/synthv_{yr}.pkl", "rb")); R = rush(yr); X = []
    for wk, dd in sorted(d.items()):
        P, M = dd["P"], dd["M"]
        for i, p in P.items():
            if p["pos"] != "QB" or p["proj"] < 10: continue
            h = [R[p["name"]][w][0] for w in range(wk - 4, wk) if w in R.get(p["name"], {}) and R[p["name"]][w][1] >= 10]
            if len(h) < 2: continue
            m = np.asarray(M[i], float); thr = max(1.5 * p["proj"], 28)
            X.append((np.log(p["proj"]), np.mean(h), float(p["act"] >= thr), float((m >= thr).mean()), p["proj"], p["act"]))
    return np.array(X)
A, B = rows(2024), rows(2025)
for nm, Z in (("2024", A), ("2025", B)):
    t = np.quantile(Z[:, 1], [1/3, 2/3])
    for k, (lo, hi) in enumerate(((-99, t[0]), (t[0], t[1]), (t[1], 999))):
        s = (Z[:, 1] > lo) & (Z[:, 1] <= hi)
        print(f"{nm} rush tercile {k} (<= {hi:.0f} yd): n {s.sum()} proj {Z[s,4].mean():.1f} act {Z[s,5].mean():.1f} real boom {Z[s,2].mean():.3f} sim boom {Z[s,3].mean():.3f}")
m0 = LogisticRegression().fit(A[:, :1], A[:, 2]); m1 = LogisticRegression().fit(A[:, :2], A[:, 2])
p0, p1 = m0.predict_proba(B[:, :1])[:, 1], m1.predict_proba(B[:, :2])[:, 1]
print(f"fit 2024 -> 2025: proj-only AUC {roc_auc_score(B[:,2], p0):.3f} ll {log_loss(B[:,2], p0):.4f} | +rush AUC {roc_auc_score(B[:,2], p1):.3f} ll {log_loss(B[:,2], p1):.4f} | coef rush {m1.coef_[0][1]:+.4f}/yd")
m2 = LogisticRegression().fit(B[:, :2], B[:, 2]); print(f"2025 own fit coef rush {m2.coef_[0][1]:+.4f}/yd; real-minus-sim boom by tercile shows whether the sim already has it")
