"""Q563e / wk 4-13 PA check: k3d20, g1.0, q3, q4 on the stored live pools (seeds 7/11/13) scored with track 3's as-of 10k re-sims (s7/s11/s13).
Boards: wk 10-13 = backtests/fields PA standings; wk 4-9 = archive PA boards (/home/user/lb). Wk 6's $600K PA board is missing: the $3K 20-max main PA (1,189) stands in."""
import os, pickle, numpy as np, pandas as pd, gzip, json
from q563 import arms_for, keyf
C = "/home/user/gridiron-sim/backtests/cache/weekly"; F = "/home/user/gridiron-sim/backtests/fields"
LB = {4: 196151358, 5: 196403753, 6: 196888339, 7: 196905288, 8: 197220774, 9: 197411850}
def board(w):
    if w in LB: v = [r["points"] for r in json.load(gzip.open(f"/home/user/lb/leaderboards/nfl/contest_{LB[w]}.json.gz"))["lineups"]]
    else: v = pd.read_csv(f"{F}/DK-2026-{w}-main_playaction_standings.csv.gz", usecols=["Points"]).Points.dropna().values
    return np.sort(np.asarray(v, float))[::-1]
rows = []
for w in range(4, 14):
    pts = board(w); p7 = pickle.load(open(f"{C}/pool_{w}_7.pkl", "rb")); Pl = p7["players"]
    if any(p.get("act") is None for p in Pl.values()): print("wk", w, "missing act for", sum(p.get("act") is None for p in Pl.values()))
    for rs in ("", "_s11", "_s13"):
        z = json.load(gzip.open(f"/home/user/q555r/sim_{w}{rs}.json.gz"))
        M = {str(p): np.asarray(s, np.float32) for p, s in zip(z["players"], z["scores"])}; nd = len(next(iter(M.values())))
        for s in (7, 11, 13):
            if not os.path.exists(f"{C}/pool_{w}_{s}.pkl"): continue
            L = [tuple(c) for c in pickle.load(open(f"{C}/pool_{w}_{s}.pkl", "rb"))["cands"]]
            T = np.stack([sum(M[i] if i in M else np.full(nd, Pl[i]["proj"], np.float32) for i in c) for c in L], 1)
            A = np.array([sum(Pl[i]["act"] or 0 for i in c) for c in L])
            ar = arms_for(L, T, Pl); ar.pop("c3"); ar.pop("c4")
            for arm, ix in ar.items():
                a = A[ix]
                rows.append(dict(wk=w, resim=rs or "_s7", seed=s, arm=arm, n=len(pts), g10=a.max() - pts[9], best_rank=int(np.searchsorted(-pts, -a.max(), side="left") + 1),
                                 bp=float((pts < a.max()).mean()), c1k=int((a >= pts[min(999, len(pts) - 1)]).sum()), pct=float(np.mean([(pts < x).mean() for x in a]))))
df = pd.DataFrame(rows); df.to_pickle("/home/user/q182/q563e.pkl")
for nm, q in (("wk 4-13", df), ("wk 4-9", df[df.wk <= 9]), ("wk 4-13 w/o wk 6", df[df.wk != 6])):
    print("==", nm); print(q.groupby("arm")[["g10", "bp", "best_rank", "c1k", "pct"]].mean().round(3))
p = df.groupby(["wk", "arm"]).g10.mean().unstack(); print((p.sub(p["k3d20"], axis=0)).round(1))
pb = df.groupby(["wk", "arm"]).best_rank.mean().unstack().round(0); print(pb)
for a in ("g1.0", "q3", "q4"):
    dd = p[a] - p["k3d20"]; print(a, "- k3d20 gap by week: mean %.1f t %.1f, wins %d/10" % (dd.mean(), dd.mean() / (dd.std() / np.sqrt(len(dd))), (dd > 0).sum()))
dd = p["g1.0"] - p["q4"]; print("g1.0 - q4: mean %.1f t %.1f" % (dd.mean(), dd.mean() / (dd.std() / np.sqrt(len(dd)))))
