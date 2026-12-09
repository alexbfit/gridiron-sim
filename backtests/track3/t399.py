"""T3-99: g5 template share (s15/s30) for the entered 20, graded on the real 20-max Play-Action boards (as t388), 5 seeds."""
import os, sys, pickle, glob, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import tot, select, C  # noqa
LD = os.path.join(os.path.dirname(C), "sabersim"); G = os.path.dirname(os.path.abspath(__file__)) + "/gen/lab"; LB = "/home/user/lb/pa"
idx = pd.read_csv(os.path.join(os.path.dirname(os.path.dirname(C)), "fields/sabersim/nfl/contests_index.csv")); rows = []
for f in sorted(glob.glob(f"{LD}/lab_*.pkl")):
    lab = pickle.load(open(f, "rb")); cid = lab["cid"]; P = lab["P"]; Mss = {i: lab["X"][i]["ss"] for i in P}
    cs = idx[(idx.date == lab["date"]) & idx.slate_name.str.contains("Main") & (idx.game_type == "Classic") & idx.name.str.contains("Play-Action") & (idx.max_per_user >= 20)]
    boards = {int(c.contest_id): (np.load(f"{LB}/contest_{c.contest_id}.npz"), c) for c in cs.itertuples() if os.path.exists(f"{LB}/contest_{c.contest_id}.npz")}
    if not boards: continue
    for s in (7, 11, 13, 17, 19):
        gb = f"{G}/genlab_{cid}_{s}_400_avg.pkl"; gr = f"{G}/genlab_{cid}_{s}_120_avg_g5.pkl"
        if not (os.path.exists(gb) and os.path.exists(gr)): continue
        Lb = [tuple(sorted(c)) for c in pickle.load(open(gb, "rb"))["cands"]]; Lr = [tuple(sorted(c)) for c in pickle.load(open(gr, "rb"))["cands"]]
        pools = {"base": Lb}
        for sh in (15, 30):
            k = round(len(Lb) * sh / 100); pools[f"s{sh}"] = list(dict.fromkeys(Lb[:len(Lb) - k] + Lr[:k]))
        for V, L in pools.items():
            A = np.array([sum(P[i]["act"] for i in c) for c in L]); T = tot(L, Mss); k3 = T.mean(0) + 3 * T.std(0); a = A[select(L, k3, 50)[0:40:2]]
            for bid, (b, c) in boards.items():
                pts, pay = b["pts"], b["pay"]; N = len(pts); r = np.searchsorted(-pts, -a, "left"); w = pay[np.minimum(r, N - 1)]
                rows.append(dict(date=lab["date"], yr=lab["date"][:4], seed=s, cid=bid, arm=V, cost=20 * c.entry_fee, win=float(w.sum()), maxw=float(w.max()), top1=int((r < .01 * N).sum())))
d = pd.DataFrame(rows); d.to_pickle(f"{C}/t399.pkl"); d["wc"] = np.minimum(d.win, 50 * d.cost)
for V in ("base", "s15", "s30"):
    line = []
    for yr in ("2024", "2025"):
        a = d[(d.arm == V) & (d.yr == yr)]; b = d[(d.arm == "base") & (d.yr == yr)]
        x = (a.groupby("date").wc.sum() - b.groupby("date").wc.sum()) / a.groupby("date").cost.sum()
        line.append(f"{yr} roi {a.win.sum()/a.cost.sum()-1:+.2f} trim {(a.win.sum()-a.maxw.nlargest(2).sum())/a.cost.sum()-1:+.2f} capdiff {x.mean():+.3f} dates w{(x>0).sum()}/l{(x<0).sum()} top1 {a.top1.sum()}")
    print(f"{V:5} " + " | ".join(line))
