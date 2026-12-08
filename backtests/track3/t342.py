"""T3-42 (queue Q79a): does the alt-ladder spread predict booms beyond projection? Logistic regression of
y = 1[actual > 2 x projection] (and y2 = 1[actual >= 25 DK points]) on log projection + position dummies (+ ladder
spread z-scored within position). Fit on 2024, scored on 2025: log-loss and AUC with vs without spread, and the spread
coefficient (with a bootstrap 90% interval)."""
import os, sys, pickle
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import *  # noqa
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score, log_loss
def rows(S):
    d = pickle.load(open(f"{C}/synthv_{S}.pkl", "rb")); R = [p for w in d.values() for p in w["P"].values() if p.get("spread") is not None]
    pos = np.array([p["pos"] for p in R]); sp = np.array([p["spread"] for p in R], float)
    for q in ("QB", "RB", "WR", "TE"): m = pos == q; sp[m] = (sp[m] - sp[m].mean()) / (sp[m].std() + 1e-9)
    X0 = np.column_stack([np.log([p["proj"] for p in R])] + [(pos == q).astype(float) for q in ("RB", "WR", "TE")])
    y = np.array([p["act"] > 2 * p["proj"] for p in R], int); y2 = np.array([p["act"] >= 25 for p in R], int)
    return X0, np.column_stack([X0, sp]), y, y2
a0, a1, ya, y2a = rows(2024); b0, b1, yb, y2b = rows(2025)
for lab, YA, YB in (("act > 2x proj", ya, yb), ("act >= 25", y2a, y2b)):
    m0 = LogisticRegression(max_iter=1000).fit(a0, YA); m1 = LogisticRegression(max_iter=1000).fit(a1, YA)
    p0, p1 = m0.predict_proba(b0)[:, 1], m1.predict_proba(b1)[:, 1]
    rng = np.random.default_rng(1); co = []
    for _ in range(200):
        k = rng.integers(0, len(YA), len(YA)); co.append(LogisticRegression(max_iter=1000).fit(a1[k], YA[k]).coef_[0, -1])
    print(f"{lab}: base rate 2025 {YB.mean():.3f} | hold log-loss base {log_loss(YB, p0):.4f} +spread {log_loss(YB, p1):.4f} | AUC {roc_auc_score(YB, p0):.3f} -> {roc_auc_score(YB, p1):.3f} | spread coef (2024) {m1.coef_[0, -1]:+.3f} 90% [{np.percentile(co, 5):+.3f}, {np.percentile(co, 95):+.3f}]")
    m1b = LogisticRegression(max_iter=1000).fit(b1, YB); print(f"   2025-fitted spread coef {m1b.coef_[0, -1]:+.3f}")
