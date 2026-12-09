"""T3-145 (Q400 part 2): 2026 Early labs on OUR blend. For each 2026 labx Early lab (W 3-13), keep the Early players found in the
stored main-slate pool (t3lib.week, matched by name+team, DST by team) and replace their SS draws with our stored main matrix (blend).
Early salaries / real actuals / boards stay from the labx lab. Writes /home/user/labe/lab_<cid>.pkl."""
import os, sys, re, glob, pickle, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import t3lib
nm = lambda s: re.sub(r"[^a-z]", "", re.sub(r"\b(jr|sr|ii|iii|iv)\b\.?", "", str(s).lower()))
TM = {"LAR": "LA", "WSH": "WAS", "JAC": "JAX"}
t = lambda x: TM.get(x, x)
for f in sorted(glob.glob("/home/user/labx/lab_*.pkl")):
    lab = pickle.load(open(f, "rb"))
    if not (lab["date"].startswith("2026") and "Early" in lab["kind"]): continue
    W = (pd.Timestamp(lab["date"]) - pd.Timestamp("2026-09-13")).days // 7 + 1
    if not 3 <= W <= 13: continue
    b, P, M = t3lib.week(W)
    key = {(("dst" + t(p["team"])) if p["pos"] == "DST" else (nm(p["name"]), t(p["team"]))): i for i, p in P.items() if i in M}
    P2, X2, miss = {}, {}, []
    for k, p in lab["P"].items():
        kk = ("dst" + t(p["team"])) if p["pos"] == "DST" else (nm(p["name"]), t(p["team"]))
        i = key.get(kk)
        if i is None: miss.append((p["name"], p["proj"])); continue
        x = np.asarray(M[i], np.float32); P2[k] = dict(p, proj=float(x.mean()), ss_proj=p["proj"]); X2[k] = {"ss": x, "avg": x, "props": x}
    out = dict(lab, P=P2, X=X2); pickle.dump(out, open(f"/home/user/labe/lab_{lab['cid']}.pkl", "wb"))
    big = sorted(miss, key=lambda z: -(z[1] or 0))[:4]
    print(W, lab["cid"], lab["kind"], "kept", len(P2), "of", len(lab["P"]), "biggest missing (ss proj):", big, flush=True)
