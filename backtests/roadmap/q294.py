"""Q294 (researcher): adaptive copies. gap = (k3[r1] - k3[r10]) / sd(k3 over the kept 50), live20 order. If gap > g: r1 x6, r2-3 x3, next 8 (= 20);
else t3x4+8. Also the inverse (x6 when gap small) as a control. g from the 2024 quantiles (q25/50/75); hold 2025 | 2026 (live pools)."""
import os, sys, glob, json, gzip, pickle, numpy as np, pandas as pd
from q279 import selc, board, prize, d
from _q264hdr import idx as idx26, C as C26, LB
I = np.arange(20); T38 = np.r_[np.tile(I[:3], 4), I[3:11]]; X6 = np.r_[np.tile(I[:1], 6), np.tile(I[1:3], 3), I[3:11]]
rows = []
for f in sorted(glob.glob("/home/user/t375b/labs/lab_*.pkl")):
    lab = pickle.load(open(f, "rb")); cid = str(lab["cid"]); P = lab["P"]; keys = list(P); pos_ = {k: j for j, k in enumerate(keys)}
    me = d[d.contest_id == cid]
    if not len(me): continue
    rooms = d[(d.slate_id == me.slate_id.iloc[0]) & (d.max_per_user == 20) & (d.entry_fee == 3)]
    boards = [board(c) for c in rooms.contest_id]; boards = [b for b in boards if len(b[0]) >= 100]
    X = np.stack([np.asarray(lab["X"][k]["ss"], np.float32) for k in keys])
    act = lambda i: (P[i].get("act_fix") if P[i].get("act_fix") is not None else P[i]["act"]) or 0
    for s in (7, 11, 13, 17, 19):
        g = f"/home/user/t375p/pools/genlab_{cid}_{s}_400_avg.pkl"
        if not os.path.exists(g): continue
        L = [tuple(c) for c in pickle.load(open(g, "rb"))["cands"]]; Lj = np.array([[pos_[i] for i in c] for c in L])
        A = np.array([sum(act(i) for i in c) for c in L]); T = sum(X[Lj[:, c]] for c in range(9)).T; k3 = T.mean(0) + 3 * T.std(0)
        kept = selc(L, k3, 50); live = kept[0:40:2]; gap = (k3[live[0]] - k3[live[9]]) / k3[kept].std(); a = A[live]
        for pts, pay in boards:
            rows.append(dict(yr=str(lab["date"])[:4], date=str(lab["date"]), seed=s, gap=gap, t38=prize(a[T38], pts, pay).sum(), x6=prize(a[X6], pts, pay).sum(), cost=60.0))
for _, c in idx26.iterrows():
    f = f"{LB}/leaderboards/nfl/contest_{c.contest_id}.json.gz"
    if not os.path.exists(f): continue
    Lb = json.load(gzip.open(f))["lineups"]; pts = np.sort(np.array([l["points"] or 0 for l in Lb], float))[::-1]; pay = np.sort(np.array([l["payout"] or 0 for l in Lb], float))[::-1]
    for seed in (7, 11, 13):
        p = f"{C26}/pool_{c.W}_{seed}.pkl"
        if not os.path.exists(p): continue
        b = pickle.load(open(p, "rb")); Pp = b.get("players") or pickle.load(open(f"{C26}/pool_{c.W}_7.pkl", "rb"))["players"]; M = b.get("matrix") or pickle.load(open(f"{C26}/pool_{c.W}_7.pkl", "rb"))["matrix"]
        if len(b["kept"]) < 40: continue
        kept = [tuple(l) for l in b["kept"]]
        if not all(i in M for l in kept for i in l): continue
        k3 = np.array([(lambda T: T.mean() + 3 * T.std())(sum(np.asarray(M[i], float) for i in l)) for l in kept]); live = kept[0:40:2]
        gap = (k3[0] - k3[18]) / k3.std(); a = np.array([sum(Pp[i]["act"] or 0 for i in l) for l in live])
        rows.append(dict(yr="2026", date=f"W{c.W}", seed=seed, gap=gap, t38=prize(a[T38], pts, pay).sum(), x6=prize(a[X6], pts, pay).sum(), cost=60.0))
df = pd.DataFrame(rows); df.to_pickle("/home/user/q182/q294.pkl")
print("gap quantiles by year:", df.groupby("yr").gap.quantile([.25, .5, .75]).unstack().round(2).to_dict("index"))
qs = df[df.yr == "2024"].gap.quantile([.25, .5, .75]).values
for nm, rule in [("t3x4+8", lambda h, g: h.t38), ("x6 always", lambda h, g: h.x6)] + [(f"x6 if gap>{g:.2f}", (lambda gg: lambda h, g: np.where(h.gap > gg, h.x6, h.t38))(g)) for g in qs] + [(f"x6 if gap<{g:.2f}", (lambda gg: lambda h, g: np.where(h.gap < gg, h.x6, h.t38))(g)) for g in qs]:
    print(f"{nm:16} " + " | ".join(f"{y}: ROI {np.sum(rule(h, None))/h.cost.sum()-1:+.1%}" for y, h in df.groupby("yr")))
