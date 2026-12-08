"""Q150d: Q150c restricted to optimizer-grade field lineups (top 20% projection in the contest, <= $1K left). which attributes predict a top-1% finish BEYOND projection? Per main Milly, sample 20k field lineups + all top 1%,
attributes z-scored within contest, logistic regression fit on 2024, scored on 2025 and 2026 (log-loss gain over proj-only
model, and top-1% rate among the model's top 5% of field lineups)."""
import os, pickle
import numpy as np
import ssload
from sklearn.linear_model import LogisticRegression
D = pickle.load(open(os.path.join(ssload.CACHE, "q150_attrs.pkl"), "rb")); best = {}
for cid, v in D.items():
    if v["date"] not in best or v["entries"] > D[best[v["date"]]]["entries"]: best[v["date"]] = cid
FEAT = ["proj", "p95", "own_logsum", "sal_left", "n_own<2", "min_own", "qb_wrte", "qb_rb", "bringback", "dst_vs_off", "flex_rb", "flex_te", "n_games", "max_game", "max_team", "n_own>25", "proj_dst"]
data = {}
rng = np.random.default_rng(0)
for d, cid in best.items():
    v = D[cid]; n = v["entries"]; q = int(.01 * n); good = np.where((v["A"]["proj"] >= np.quantile(v["A"]["proj"], .8)) & (v["A"]["sal_left"] <= 1000))[0]; idx = np.unique(np.concatenate([good[good < q], rng.choice(good, min(len(good), 20000), replace=False)]))
    X = np.stack([v["A"][k][idx] for k in FEAT], 1).astype(float); full = np.stack([v["A"][k] for k in FEAT], 1)
    X = (X - full.mean(0)) / (full.std(0) + 1e-9); y = (idx < q).astype(int)
    nq = (good < q).sum(); w = np.where(y == 1, 1.0, (len(good) - nq) / max(1, (y == 0).sum())); w = np.where(y == 1, 1.0, w)  # reweight sample to field
    data.setdefault(d[:4], []).append((X, y, w))
def stack(yr): X, y, w = zip(*data[yr]); return np.vstack(X), np.concatenate(y), np.concatenate(w)
Xtr, ytr, wtr = stack("2024")
for name, cols in (("proj only", [0]), ("proj+p95", [0, 1]), ("all", list(range(len(FEAT))))):
    m = LogisticRegression(C=1.0, max_iter=2000).fit(Xtr[:, cols], ytr, sample_weight=wtr)
    out = []
    for yr in ("2024", "2025", "2026"):
        X, y, w = stack(yr); p = np.clip(m.predict_proba(X[:, cols])[:, 1], 1e-6, 1 - 1e-6)
        ll = -np.sum(w * (y * np.log(p) + (1 - y) * np.log(1 - p))) / w.sum()
        # top 1% rate among model's top 5% (weighted), per contest averaged
        rates = []
        for Xc, yc, wc in data[yr]:
            pc = m.predict_proba(Xc[:, cols])[:, 1]; o = np.argsort(-pc); cw = np.cumsum(wc[o]); sel = o[cw <= .05 * wc.sum()]
            rates.append(np.sum(wc[sel] * yc[sel]) / np.sum(wc[sel]) / (np.sum(wc * yc) / wc.sum()))
        out.append(f"{yr} logloss {ll*1000:.3f}e-3 lift@5% {np.mean(rates):.2f}")
    print(f"{name:10}", " | ".join(out))
    if name == "all": print("  coefs:", ", ".join(f"{k} {c:+.2f}" for k, c in zip(FEAT, m.coef_[0])))
# per-season fits for coefficient stability
for yr in ("2024", "2025", "2026"):
    X, y, w = stack(yr); m = LogisticRegression(C=1.0, max_iter=2000).fit(X, y, sample_weight=w)
    print(yr, "fit coefs:", ", ".join(f"{k} {c:+.2f}" for k, c in zip(FEAT, m.coef_[0])))
