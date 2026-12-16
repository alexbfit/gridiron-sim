"""Q642 build (from q640_build): 2026 MAIN labs wk 3-13 with X pp (props) and ppw (wind haircut: QB/WR/TE x (1 - .012 (wind - 9)) at forecast wind >= 10).
Old doc: Q640 build: 2026 Sun-Mon labs (wk 3-13), out-of-time check of the Sun-Mon rank-by-proj rule (Q495).
Players = SS players file for the Sun-Mon slate. Draws: SS quantile ladders on the T3-75 Gaussian copula (role correlations),
3 independent 10k sets (t1-t3), rescaled to 'pp' means = the live main-week props (cache/weekly pool_<w>_7 players['props'],
matched by name+team) where present, else SS proj x the Q495 PF factor for unmatched (SNF/MNF) players. Writes /home/user/labx/lab_<cid>.pkl
(2,000-draw 'pp' for the generator; kind 'Sun-Mon 2026') and /home/user/q642/draws/draws_<cid>.npz."""
import os, sys, glob, pickle, re, unicodedata, numpy as np, pandas as pd
sys.path.insert(0, "/home/user/t3")
from scipy import stats
import importlib.util
src = open("/home/user/t3/t375_build.py").read().split("YEARS =")[0]; g = {"__file__": "/home/user/t3/t375_build.py"}; exec(compile(src.replace("from t3lib import C as WC, np  # noqa", "import numpy as np").replace("import ssload", "").replace("OUT = ssload.CACHE", ""), "t375", "exec"), g)
cor, qf, nk = g["cor"], g["qf"], g["nk"]
PL = "/home/user/gridiron-sim/backtests/fields/sabersim/nfl/players"; C = "/home/user/gridiron-sim/backtests/cache/weekly"
d = pd.read_csv("/home/user/lb/contests_index.csv", dtype={"contest_id": str}); PF = {"QB": .95, "RB": .80, "WR": .90, "TE": .90}
for f in sorted([g for g in glob.glob(f"{PL}/2026-*Main*.csv.gz") if "Sun-Mon" not in g]):
    date = os.path.basename(f)[:10]; W = (pd.Timestamp(date) - pd.Timestamp("2026-09-13")).days // 7 + 1
    if not os.path.exists(f"{C}/pool_{W}_7.pkl"): continue
    rooms = d[(d.date == date) & d.slate_name.str.contains("Main") & ~d.slate_name.str.contains("Sun-Mon") & (d.game_type == "Classic")]
    if not len(rooms): print(date, "no rooms"); continue
    cid = rooms.sort_values("entries").contest_id.iloc[-1]; fn = f"/home/user/labx/lab_{cid}.pkl"
    if os.path.exists(fn) and os.path.exists(f"/home/user/q642/draws/draws_{cid}.npz"): continue
    S = pd.read_csv(f); S = S[S.pos.isin(["QB", "RB", "WR", "TE", "DST"]) & (S.salary > 0) & (S.proj > .3) & S.p99.notna()].reset_index(drop=True)
    pl = S.to_dict("records")
    for p in pl:
        p["rk"] = sum(1 for q in pl if q["team"] == p["team"] and q["pos"] == p["pos"] and q["proj"] > p["proj"]); p["game"] = "_".join(sorted([p["team"], p["opp"]]))
    n = len(pl); R = np.eye(n)
    for a in range(n):
        for b in range(a + 1, n):
            if pl[a]["game"] == pl[b]["game"]: R[a, b] = R[b, a] = cor(pl[a], pl[b])
    w, V = np.linalg.eigh(R); R = V @ np.diag(np.clip(w, 1e-3, None)) @ V.T; dd = np.sqrt(np.diag(R)); R = R / dd[:, None] / dd[None, :]; Lc = np.linalg.cholesky(R).T
    mp = pickle.load(open(f"{C}/pool_{W}_7.pkl", "rb"))["players"]
    pk = {(nk(q["name"]), q["team"]): q.get("props") for q in mp.values() if q["pos"] != "DST"}; dk = {q["team"]: q["proj"] for q in mp.values() if q["pos"] == "DST"}
    mu = []
    for p in pl:
        v = dk.get(p["team"]) if p["pos"] == "DST" else pk.get((nk(p["name"]), p["team"]))
        mu.append(float(v) if v else p["proj"] * (PF.get(p["pos"], 1.0) if (nk(p["name"]), p["team"]) not in pk and p["pos"] != "DST" else 1.0))
    mu = np.maximum(np.array(mu), .1); rng = np.random.default_rng(int(cid) % 2**31); sets = {}
    for t in ("t1", "t2", "t3"):
        Z = stats.norm.cdf(rng.standard_normal((10000, n)) @ Lc); x = np.stack([qf(p)(Z[:, k]) for k, p in enumerate(pl)], 1)
        sets[t] = (x * (mu / np.maximum(x.mean(0), .1))[None, :]).astype(np.float32)
    np.savez_compressed(f"/home/user/q642/draws/draws_{cid}.npz", **sets)
    P = {k: dict(name=p["name"], pos=p["pos"], team=p["team"], opp=p["opp"], salary=float(p["salary"]), game=p["game"], act=float(p["actual"]) if p["actual"] == p["actual"] else 0.0,
                 proj=float(mu[k]), ssproj=p["proj"], own=p["proj_own_mme"], status="") for k, p in enumerate(pl)}
    import json; WD = json.load(open("/home/user/q642/wind2026.json")).get(str(W), {})
    hc = np.array([1 - .012 * (WD[p["team"]] - 9) if p["team"] in WD and p["pos"] in ("QB", "WR", "TE") else 1.0 for p in pl], np.float32)
    X = {k: {"pp": sets["t1"][:2000, k].copy(), "ppw": sets["t1"][:2000, k] * hc[k]} for k in P}
    for k in P: P[k]["hc"] = float(hc[k])
    pickle.dump(dict(date=date, W=W, cid=cid, kind="Main 2026", P=P, X=X, hc=hc), open(fn, "wb"))
    print(date, "wk", W, cid, "players", n, "props-matched", int(sum(((nk(p["name"]), p["team"]) in pk) for p in pl)), flush=True)
