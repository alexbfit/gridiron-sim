"""T3-88 (Q200): the n20 pick rules graded on the real 20-max Play-Action boards (the room the Sunday 20 is played in), 2024 | 2025,
5 seeds. Boards: SaberSim leaderboard JSON -> /home/user/lb/pa/contest_<id>.npz (pts desc, payout). Arms (all 20 lineups, k3 + 35%
unless noted): live = kept50[0:40:2]; sel20; cap50; floor1.2 (QB-game floor on the 50, then every other); k2 / k4 (kept50 by k).
Metrics: ROI pooled and trimmed (top 2 single wins removed per arm-year), cash rate, top-1% / top-0.1% picks per 20."""
import os, sys, pickle, glob, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import tot, select, C  # noqa
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "t347.py")).read(); exec(src[src.index("def fsel"):src.index("FS = ")])
LD = os.path.join(os.path.dirname(C), "sabersim"); G = os.path.dirname(os.path.abspath(__file__)) + "/gen/lab"; LB = "/home/user/lb/pa"
idx = pd.read_csv(os.path.join(os.path.dirname(os.path.dirname(C)), "fields/sabersim/nfl/contests_index.csv"))
rows = []
for f in sorted(glob.glob(f"{LD}/lab_*.pkl")):
    lab = pickle.load(open(f, "rb")); cid = lab["cid"]; P = lab["P"]; Mss = {i: lab["X"][i]["ss"] for i in P}
    cs = idx[(idx.date == lab["date"]) & idx.slate_name.str.contains("Main") & (idx.game_type == "Classic") & idx.name.str.contains("Play-Action") & (idx.max_per_user >= 20)]
    boards = {int(c.contest_id): (np.load(f"{LB}/contest_{c.contest_id}.npz"), c) for c in cs.itertuples() if os.path.exists(f"{LB}/contest_{c.contest_id}.npz")}
    if not boards: continue
    games = sorted({P[i]["game"] for i in P}); Gm = np.stack([sum(Mss[i].astype(float) for i in P if P[i]["game"] == g) for g in games])
    ptop = dict(zip(games, np.bincount(Gm.argmax(0), minlength=len(games)) / Gm.shape[1]))
    for s in (7, 11, 13, 17, 19):
        g = f"{G}/genlab_{cid}_{s}_400_avg.pkl"
        if not os.path.exists(g): continue
        L = [tuple(c) for c in pickle.load(open(g, "rb"))["cands"]]; A = np.array([sum(P[i]["act"] for i in c) for c in L])
        T = tot(L, Mss); mu, sd = T.mean(0), T.std(0); k3 = mu + 3 * sd
        k50 = select(L, k3, 50)
        sel = {"live": k50[0:40:2], "sel20": select(L, k3, 20), "cap50": select(L, k3, 20, .5),
               "floor1.2": fsel(L, k3, 50, P, {g_: np.ceil(p * 50 * 1.2) for g_, p in ptop.items()})[0:40:2],
               "k2": select(L, mu + 2 * sd, 50)[0:40:2], "k4": select(L, mu + 4 * sd, 50)[0:40:2]}
        for bid, (b, c) in boards.items():
            pts, pay = b["pts"], b["pay"]; N = len(pts)
            for V, kept in sel.items():
                a = A[kept]; r = np.searchsorted(-pts, -a, "left"); w = pay[np.minimum(r, N - 1)]
                rows.append(dict(date=lab["date"], yr=lab["date"][:4], seed=s, cid=bid, N=N, fee=c.entry_fee, arm=V, cost=len(a) * c.entry_fee,
                                 win=float(w.sum()), maxw=float(w.max()), cash=float((w > 0).mean()), top1=int((r < .01 * N).sum()), top01=int((r < .001 * N).sum())))
d = pd.DataFrame(rows); d.to_pickle(f"{C}/t388.pkl")
print("contests:", d.groupby("yr").cid.nunique().to_dict(), "sizes median", int(d.N.median()))
for V in ("live", "sel20", "cap50", "floor1.2", "k2", "k4"):
    line = []
    for yr in ("2024", "2025"):
        a = d[(d.arm == V) & (d.yr == yr)]; b = d[(d.arm == "live") & (d.yr == yr)].set_index(["date", "seed", "cid"])
        roi = a.win.sum() / a.cost.sum() - 1; trim = (a.win.sum() - a.maxw.nlargest(2).sum()) / a.cost.sum() - 1
        dd = a.set_index(["date", "seed", "cid"]).win - b.win
        line.append(f"{yr} roi {roi:+.2f} trim {trim:+.2f} cash {a.cash.mean():.3f} top1% {a.top1.sum():4d} top.1% {a.top01.sum():3d} w{(dd>0).sum()}/l{(dd<0).sum()}")
    print(f"{V:9} " + " | ".join(line))
