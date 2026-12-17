"""TC2: decompose TC1's field miscalibration. Per slate: real field mean / sd / top-1% / top-0.1% bars vs the sim's (field lineups' sim
totals: mean of draw means, mean per-draw sd, and per-draw 99/99.9th pct averaged over draws). Also player level: mean sim vs actual
for players used by the field (ownership-weighted)."""
import os, sys, gzip, csv, pickle, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import tot  # noqa
B = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, B + "/sabersim"); import ssload  # noqa
ix = [r for r in ssload.index() if "Main" in r["slate_name"] and r["date"] >= "2026-09-01"]; big = {}
for r in ix:
    if r["date"] not in big or int(r["entries"]) > int(big[r["date"]]["entries"]): big[r["date"]] = r
rows = []
for d, r in sorted(big.items()):
    W = (pd.Timestamp(d) - pd.Timestamp("2026-09-13")).days // 7 + 1
    if not 3 <= W <= 13: continue
    z = ssload.field(r); pts = np.asarray(z["pts"], float)
    sp = list(csv.DictReader(gzip.open(os.path.join(ssload.ROOT, "players", os.path.basename(r["slate_dir"]) + ".csv.gz"), "rt")))
    dk = {(p["name"], p["team"]): str(p["dk_id"]) for p in sp}; ids = [dk.get((p["name"], p["team"])) for p in z["pl"]]
    l = pickle.load(open(f"/home/user/lab26_s7/lab_{W}.pkl", "rb")); M = {i: np.asarray(l["X"][i]["f100"], np.float32)[:4000] for i in l["X"]}
    s = np.random.default_rng(W).choice(len(z["P"]), 20000, replace=False)
    Fd = [tuple(ids[int(u)] for u in z["P"][k]) for k in s]; ok = [all(i in M for i in c) for c in Fd]
    Fd = [c for c, o in zip(Fd, ok) if o]; ap = pts[s][np.array(ok)]
    T = tot(Fd, M)
    rows.append(dict(W=W, real_mean=ap.mean(), sim_mean=T.mean(), real_sd=ap.std(), sim_sd_within=T.std(1).mean(), sim_sd_lineup=T.std(0).mean(),
                     real_p99=np.quantile(pts, .99), sim_p99=np.quantile(T, .99, axis=1).mean(), real_p999=np.quantile(pts, .999), sim_p999=np.quantile(T, .999, axis=1).mean(),
                     sim_p999_sd=np.quantile(T, .999, axis=1).std()))
    print(rows[-1], flush=True)
D = pd.DataFrame(rows); print(D.round(1).to_string()); print(D.mean().round(2).to_dict())
