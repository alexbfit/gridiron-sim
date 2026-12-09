"""T3-120: roadmap Q156b's check (does the sim separate real 2026 Milly top-0.1% entries from the rest?) on re-sim arms.
For each real entry: p = P(entry >= the slate's sim top-0.1% bar) over the arm's draws; metric = mean p of real top-0.1% entries /
mean p of the rest (per week and pooled), and AUC of p. Arms: live pool matrix, re-sim base / new (Q203) / dep / deptw."""
import os, sys, re, pickle, numpy as np, pandas as pd
B = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, B); sys.path.insert(0, B + "/sabersim"); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths, ssload  # noqa
from rslib import resim
from scipy import stats
C = paths.cache("weekly"); nm = lambda s: re.sub(r"[^a-z]", "", re.sub(r"\b(jr|sr|ii|iii|iv)\b\.?", "", str(s).lower()))
ARMS = sys.argv[1].split(",") if len(sys.argv) > 1 else ["live", "base", "new", "dep", "deptw"]
ix = [r for r in ssload.index() if "Main" in r["slate_name"] and r["date"].startswith("2026-") and r["date"][5:7] >= "09"]
big = {}
for r in ix:
    if r["date"] not in big or int(r["entries"]) > int(big[r["date"]]["entries"]): big[r["date"]] = r
recs = []
for date, r in sorted(big.items()):
    W = (pd.Timestamp(date) - pd.Timestamp("2026-09-13")).days // 7 + 1; f = f"{C}/pool_{W}_7.pkl"
    if not os.path.exists(f) or not 3 <= W <= 13: continue
    b = pickle.load(open(f, "rb")); P, M = b["players"], b["matrix"]
    Ms = {a: (M if a == "live" else resim(W, a)) for a in ARMS}
    if os.environ.get("INJ"):   # Q352: live blend means injected (multiplicative per player)
        Ms = {a: (MM if a == "live" else {i: (x * np.float32(np.mean(M[i]) / max(float(np.mean(x)), 1e-6)) if i in M and np.mean(x) > 0 else x) for i, x in MM.items()}) for a, MM in Ms.items()}
    ids = [i for i in M if all(i in Ms[a] for a in ARMS)]; col = {i: j for j, i in enumerate(ids)}
    key = {(("dst" + P[i]["team"]) if P[i]["pos"] == "DST" else (nm(P[i]["name"]), P[i]["team"])): i for i in ids}
    z = ssload.field(r); pl = z["pl"]; mp = {}
    for u, p in enumerate(pl):
        k = ("dst" + p["team"]) if p["pos"].startswith("DST") else (nm(p["name"]), p["team"])
        if k in key: mp[u] = col[key[k]]
    rng = np.random.default_rng(W); R = z["P"]; pts = np.asarray(z["pts"]); s = rng.choice(len(R), min(len(R), 30000), replace=False); R, rp = R[s], pts[s]
    ok = np.array([all(int(u) in mp for u in row) for row in R]); R, rp = R[ok], rp[ok]; J = np.vectorize(lambda u: mp[int(u)])(R)
    top01 = np.sort(pts)[::-1][max(0, int(len(pts) * .001) - 1)]; hit = rp >= top01; row = dict(W=W, n=len(R), hits=int(hit.sum()))
    for a in ARMS:
        X = np.stack([np.asarray(Ms[a][i], np.float32) for i in ids]); S = sum(X[J[:, c]] for c in range(9)); bar = np.quantile(S, .999, axis=0); p_ = (S >= bar[None, :]).mean(1)
        row[a] = p_[hit].mean() / max(p_[~hit].mean(), 1e-9); row[a + "_auc"] = stats.mannwhitneyu(p_[hit], p_[~hit]).statistic / (hit.sum() * (~hit).sum()) if hit.sum() else np.nan
        recs.append(pd.DataFrame(dict(W=W, arm=a, p=p_, hit=hit)))
    print({k: (round(v, 3) if isinstance(v, float) else v) for k, v in row.items()}, flush=True)
D = pd.concat(recs, ignore_index=True)
for a in ARMS:
    d = D[D.arm == a]; print(f"{a:6} pooled ratio {d[d.hit].p.mean() / d[~d.hit].p.mean():.3f}  AUC {stats.mannwhitneyu(d[d.hit].p, d[~d.hit].p).statistic / (d.hit.sum() * (~d.hit).sum()):.3f}  hits {d.hit.sum()}")
