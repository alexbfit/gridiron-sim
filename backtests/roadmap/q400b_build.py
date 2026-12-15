"""Q400 part 2: 2026 Early Only labs (weeks 3-13) get the LIVE main-slate blend draws (cache/weekly pool_<wk>_7.pkl matrix, our real blend) for matched players as X[i]['bl']; unmatched keep ss. Sets lab['q400b'] = match share."""
import glob, pickle, os, datetime, numpy as np
C = "/home/user/gridiron-sim/backtests/cache/weekly"
for g in sorted(glob.glob("/home/user/labx/lab_*.pkl")):
    e = pickle.load(open(g, "rb")); dt = str(e["date"])
    if "Early" not in e.get("kind", "") or dt < "2026" or e.get("q400b"): continue
    wk = (datetime.date.fromisoformat(dt[:10]) - datetime.date(2026, 9, 13)).days // 7 + 1; f = f"{C}/pool_{wk}_7.pkl"
    if not os.path.exists(f): print("no matrix", dt, wk); continue
    z = pickle.load(open(f, "rb")); key = {(p["name"], p["team"]): i for i, p in z["players"].items()}; M = z["matrix"]
    n0 = len(next(iter(e["X"].values()))["ss"]); hit = 0
    for i, p in e["P"].items():
        j = key.get((p["name"], p["team"]))
        if j is not None and j in M:
            d = np.asarray(M[j], np.float32); e["X"][i]["bl"] = np.resize(d, n0) if len(d) != n0 else d; hit += 1
        else: e["X"][i]["bl"] = e["X"][i]["ss"]
    e["q400b"] = round(hit / len(e["P"]), 3); pickle.dump(e, open(g + ".tmp", "wb")); os.replace(g + ".tmp", g)
    print(dt, "wk", wk, "match", e["q400b"], "draws", n0, len(next(iter(M.values()))))
