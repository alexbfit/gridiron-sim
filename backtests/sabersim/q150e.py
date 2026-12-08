"""Q150e: does pre-lock projected ownership predict a player's actual beyond SaberSim's projection? Main Milly slates, players with
proj >= 3. Residual = actual - proj; OLS on ownership vs proj and salary-implied ownership, per season and position. Actuals are the
lineup-solved DK points for rostered players (unrostered players keep SS actual)."""
import os, pickle
import numpy as np
import ssload
D = pickle.load(open(os.path.join(ssload.CACHE, "q150_attrs.pkl"), "rb")); best = {}
for cid, v in D.items():
    if v["date"] not in best or v["entries"] > D[best[v["date"]]]["entries"]: best[v["date"]] = cid
rows = []
ix = {r["contest_id"]: r for r in ssload.index()}
for d, cid in sorted(best.items()):
    z = ssload.field(ix[cid])
    for p in z["pl"]:
        if np.isnan(p["proj"]) or p["proj"] < 3 or np.isnan(p["actual"]) or np.isnan(p["proj_own_mme"]): continue
        rows.append((int(d[:4]), p["pos"], p["proj"], p["actual"], p["proj_own_mme"], p["sal"], p["p95"], d))
yr = np.array([r[0] for r in rows]); pos = np.array([r[1] for r in rows]); proj, act, own, sal, p95 = (np.array([r[k] for r in rows], float) for k in (2, 3, 4, 5, 6))
for y in (2024, 2025, 2026):
    for ps in ("ALL", "QB", "RB", "WR", "TE", "DST"):
        m = (yr == y) & ((pos == ps) | (ps == "ALL"))
        if m.sum() < 50: continue
        # within position: residual on log own controlling for proj and salary
        X = np.column_stack([np.ones(m.sum()), proj[m], sal[m] / 1000, np.log(own[m] + 0.5)]); b, *_ = np.linalg.lstsq(X, act[m], rcond=None)
        res = act[m] - X @ b; se = np.sqrt(np.sum(res ** 2) / (m.sum() - 4) * np.linalg.inv(X.T @ X)[3, 3])
        X0 = X[:, :3]; b0, *_ = np.linalg.lstsq(X0, act[m], rcond=None)
        print(f"{y} {ps:3} n {m.sum():5} | actual ~ proj+sal+log(own): own coef {b[3]:+.2f} (t {b[3] / se:+.1f}), proj coef {b[1]:+.2f} | R2 gain {(np.var(act[m] - X0 @ b0) - np.var(res)) / np.var(act[m]) * 100:.2f}%")
