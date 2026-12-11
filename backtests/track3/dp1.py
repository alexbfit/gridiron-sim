"""DP1: classic duplication of our entered 20 on the real 2026 main Millys (wk 3-13, PR-41 f100 pools, 3 sims): for each entered lineup,
number of identical 9-player sets in the real field (any order). Also the field's copies distribution for top-0.1% lineups."""
import os, sys, gzip, csv, pickle, numpy as np, pandas as pd
from collections import Counter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import tot, select  # noqa
B = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, B + "/sabersim"); import ssload  # noqa
ix = [r for r in ssload.index() if "Main" in r["slate_name"] and r["date"] >= "2026-09-01"]; big = {}
for r in ix:
    if r["date"] not in big or int(r["entries"]) > int(big[r["date"]]["entries"]): big[r["date"]] = r
rows = []
for d, r in sorted(big.items()):
    W = (pd.Timestamp(d) - pd.Timestamp("2026-09-13")).days // 7 + 1
    if not 3 <= W <= 13: continue
    z = ssload.field(r); pl = z["pl"]; sp = list(csv.DictReader(gzip.open(os.path.join(ssload.ROOT, "players", os.path.basename(r["slate_dir"]) + ".csv.gz"), "rt")))
    dkid = {(p["name"], p["team"]): str(p["dk_id"]) for p in sp}; ids = [dkid.get((p["name"], p["team"])) for p in pl]
    C = Counter(frozenset(ids[u] for u in row) for row in z["P"]); N = len(z["P"]); t01 = np.sort(z["pts"])[::-1][int(N * .001) - 1]
    topc = [C[frozenset(ids[u] for u in row)] for row, p in zip(z["P"], z["pts"]) if p >= t01]
    for sd in ("s7", "s11", "s13"):
        l = pickle.load(open(f"/home/user/lab26_{sd}/lab_{W}.pkl", "rb")); M = {i: l["X"][i]["f100"] for i in l["X"]}
        L = pickle.load(open(f"/home/user/lab26_{sd}/gen/lab/genlab_{W}_7_400_f100_live.pkl", "rb"))["cands"]; T = tot(L, M); k3 = T.mean(0) + 3 * T.std(0); kk = select(L, k3, 50)
        ent = list(kk[:11]); cp = [C[frozenset(L[j])] for j in ent]
        rows.append(dict(W=W, sd=sd, N=N, top3_copies=np.mean(cp[:3]), next8_copies=np.mean(cp[3:]), any_dup=np.mean([c > 0 for c in cp]), max_copies=max(cp), field_top01_med=np.median(topc), field_top01_dup=np.mean([c > 1 for c in topc])))
D = pd.DataFrame(rows); print(D.groupby("W").mean(numeric_only=True).round(2).to_string()); print(D.mean(numeric_only=True).round(3).to_dict())
