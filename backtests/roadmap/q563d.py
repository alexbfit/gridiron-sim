"""Q563d: 2026 wk 10-13 live PA check of the QB-capped k3 arms vs k3d20 / g1.0 on track 3's as-of 10k re-sims (RESIM '', _s11, _s13 = re-draw control).
Core hits: main's top10_anatomy cores (QB + same-team pass catchers of each real top-10); a hit = at least one of our 20 holds the whole core."""
import os, pickle, numpy as np, pandas as pd, gzip, json
from q563 import arms_for, keyf
C = "/home/user/gridiron-sim/backtests/cache/weekly"; F = "/home/user/gridiron-sim/backtests/fields"
an = pd.read_csv("/mnt/project-files/research/live/top10_anatomy.csv")
rows = []
for w in (10, 11, 12, 13):
    pts = np.sort(pd.read_csv(f"{F}/DK-2026-{w}-main_playaction_standings.csv.gz", usecols=["Points"]).Points.dropna().astype(float).values)[::-1]
    cores = [c.split(" + ") for c in an[an.slate == f"DK-2026-{w}-main"].core.dropna()]
    p7 = pickle.load(open(f"{C}/pool_{w}_7.pkl", "rb")); Pl = p7["players"]
    for rs in ("", "_s11", "_s13"):
        z = json.load(gzip.open(f"/home/user/q555r/sim_DK-2026-{w}-main{rs}.json.gz" if os.path.exists(f"/home/user/q555r/sim_DK-2026-{w}-main{rs}.json.gz") else f"/home/user/q555r/sim_{w}{rs}.json.gz"))
        M = {str(p): np.asarray(s, np.float32) for p, s in zip(z["players"], z["scores"])}; nd = len(next(iter(M.values())))
        for s in (7, 11, 13):
            f = f"{C}/pool_{w}_{s}.pkl"
            if not os.path.exists(f): continue
            L = [tuple(c) for c in pickle.load(open(f, "rb"))["cands"]]
            T = np.stack([sum(M[i] if i in M else np.full(nd, Pl[i]["proj"], np.float32) for i in c) for c in L], 1)
            A = np.array([sum(Pl[i]["act"] or 0 for i in c) for c in L])
            for arm, ix in arms_for(L, T, Pl).items():
                a = A[ix]; names = [{Pl[i]["name"] for i in L[j]} for j in ix]
                hits = sum(any(set(c) <= nm for nm in names) for c in cores)
                rows.append(dict(wk=w, resim=rs or "_s7", seed=s, arm=arm, nqb=len({keyf(L[j], Pl, "q") for j in ix}), g10=a.max() - pts[9],
                                 best_rank=int(np.searchsorted(-pts, -a.max(), side="left") + 1), c1k=int((a >= pts[999]).sum()),
                                 pct=float(np.mean([(pts < x).mean() for x in a])), core_hits=hits, n_cores=len(cores)))
df = pd.DataFrame(rows); df.to_pickle("/home/user/q182/q563d.pkl")
print(df.groupby("arm")[["nqb", "g10", "best_rank", "c1k", "pct", "core_hits"]].mean().round(3))
print(df.groupby(["arm", "wk"]).core_hits.mean().unstack().round(2))
print(df.groupby(["arm", "resim"]).g10.mean().unstack().round(1))
