"""Q554d: 2026 live check of g1.0 vs the k3 distinct 20 on the stored live pools (pool_W_S.pkl: live 400 candidates, 2k-draw matrix; seeds 11/13 reuse the week's seed-7 stored matrix and players)
for weeks with the real main Play-Action standings in backtests/fields (wk 10-13). Actual = pool 'act' sums; board = standings Points."""
import os, pickle, numpy as np, pandas as pd
from q279 import selc
from q550 import greedy
import gzip, json, sys as _s
MAT = os.environ.get("MAT", "stored")   # stored = the pool's 2k matrix; 10k = track 3's as-of live10k_asof_c re-sim (/home/user/q555r)
def mat10k(w):
    d = json.load(gzip.open(f"/home/user/q555r/sim_{w}{os.environ.get('RESIM', '')}.json.gz")); return {str(p): np.asarray(s, np.float32) for p, s in zip(d["players"], d["scores"])}
C = "/home/user/gridiron-sim/backtests/cache/weekly"; F = "/home/user/gridiron-sim/backtests/fields"
rows = []
for w in (10, 11, 12, 13):
    pts = np.sort(pd.read_csv(f"{F}/DK-2026-{w}-main_playaction_standings.csv.gz", usecols=["Points"]).Points.dropna().astype(float).values)[::-1]
    for s in (7, 11, 13):
        f = f"{C}/pool_{w}_{s}.pkl"
        if not os.path.exists(f): continue
        p = pickle.load(open(f, "rb")); L = [tuple(c) for c in p["cands"]]; p7 = pickle.load(open(f"{C}/pool_{w}_7.pkl", "rb")); M = p7["matrix"] if MAT == "stored" else mat10k(w); Pl = p7["players"]
        T = np.stack([sum(np.asarray(M[i], np.float32) if i in M else np.full(len(next(iter(M.values()))), Pl[i]["proj"], np.float32) for i in c) for c in L], 1)
        A = np.array([sum(Pl[i]["act"] or 0 for i in c) for c in L]); k3 = T.mean(0) + 3 * T.std(0)
        for arm, ix in (("k3d20", np.array(selc(L, k3, 50)[:20])), ("g1.0", greedy(T >= T.max(1).mean(), k3))):
            a = A[ix]; rk = np.searchsorted(-pts, -a.max(), side="left") + 1
            rows.append(dict(wk=w, seed=s, arm=arm, n=len(pts), best=a.max(), tenth=pts[9], g10=a.max() - pts[9], best_rank=int(rk),
                             c1k=int((a >= pts[999]).sum()), c01=int((a >= pts[int(.001 * len(pts)) - 1]).sum()), pct=float(np.mean([(pts < x).mean() for x in a]))))
df = pd.DataFrame(rows); print(df.to_string(index=False))
print(df.groupby("arm")[["g10", "best_rank", "c1k", "c01", "pct"]].mean().round(3))
w = df.pivot_table(index=["wk", "seed"], columns="arm", values="g10"); print("g1.0 - k3d20 gap by week-seed:", (w["g1.0"] - w["k3d20"]).round(1).tolist())
