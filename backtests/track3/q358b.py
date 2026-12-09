"""T3-128: does our live blend over-project receivers whose regular teammate is freshly out? 2026 wk 3-13 pools (t3lib) vs q358 table."""
import os, sys, re, unicodedata, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import *  # noqa
X = pd.read_pickle("/home/user/nfv/q358.pkl"); X = X[X.season == 2026]
# fresh-out regulars by team-week with their prior share
NF = "/home/user/nfv"
def nk(x): x = unicodedata.normalize("NFKD", str(x)).encode("ascii", "ignore").decode().lower(); x = re.sub(r"\b(jr|sr|ii|iii|iv)\b", "", x); return re.sub("[^a-z]", "", x)
tm = X.groupby(["week", "team"]).miss_all.first(); tms = X.groupby(["week", "team", "position"]).miss_same.first()
rows = []
for W in range(3, 14):
    b, P, M = week(W)
    for i, p in P.items():
        if p["pos"] not in ("WR", "TE", "RB") or p.get("act") is None or (p.get("proj") or 0) < 6: continue
        t = p["team"]; t = {"JAX": "JAX", "LAR": "LA", "WSH": "WAS"}.get(t, t)
        ma = float(tm.get((W, t), 0) or 0); msm = float(tms.get((W, t, p["pos"]), 0) or 0)
        rows.append((W, p["pos"], p["proj"], p["act"], ma, msm, float(np.mean(M[i])) if i in M else np.nan))
D = pd.DataFrame(rows, columns=["W", "pos", "proj", "act", "miss_all", "miss_same", "mmean"]); D["err"] = D.act - D.proj
for nm, m in (("no teammate out", D.miss_all == 0), ("teammate out (any)", D.miss_all > 0), ("same-pos teammate out", D.miss_same > 0), ("same-pos out >= .15 share", D.miss_same >= .15)):
    x = D[m]; print(f"{nm:28} n {m.sum():4}  act - blend {x.err.mean():+.2f} (se {x.err.std()/np.sqrt(max(len(x),1)):.2f})  by pos " + str(x.groupby('pos').err.mean().round(2).to_dict()))
