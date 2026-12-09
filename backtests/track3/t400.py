"""T3-100 (Q280): t3x4+8 in $3 20-max Play-Action rooms: one genlab seed at 1,200 candidates (seed 7, rule wr10 = no-op) vs the
3-seed union 7/11/13 (400 each, deduped) vs single seed 7 (400). k3 + 35% kept 50 every other -> 20; t3x4+8 = top 3 x4 + next 8.
Prizes merged into the real board, ties split (roadmap q279 prize()). Also live20."""
import os, sys, pickle, glob, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import tot, select, C  # noqa
LD = os.path.join(os.path.dirname(C), "sabersim"); G = os.path.dirname(os.path.abspath(__file__)) + "/gen/lab"; LB = "/home/user/lb/pa"
idx = pd.read_csv(os.path.join(os.path.dirname(os.path.dirname(C)), "fields/sabersim/nfl/contests_index.csv")); rows = []
def prize(ours, pts, pay):
    allp = np.sort(np.concatenate([pts, ours]))[::-1]; pay = np.concatenate([pay, np.zeros(len(ours) + 5)]); cp = np.concatenate([[0], np.cumsum(pay)])
    above = np.searchsorted(-allp, -ours - .005, side="left"); tie = np.searchsorted(-allp, -ours + .005, side="right") - above
    return (cp[above + tie] - cp[above]) / tie
for f in sorted(glob.glob(f"{LD}/lab_*.pkl")):
    lab = pickle.load(open(f, "rb")); cid = lab["cid"]; P = lab["P"]; Mss = {i: lab["X"][i]["ss"] for i in P}
    g12 = f"{G}/genlab_{cid}_7_1200_avg_wr10.pkl"
    if not os.path.exists(g12): continue
    cs = idx[(idx.date == lab["date"]) & idx.slate_name.str.contains("Main") & (idx.game_type == "Classic") & idx.name.str.contains("Play-Action") & (idx.max_per_user == 20) & (idx.entry_fee == 3)]
    boards = [(np.load(f"{LB}/contest_{c.contest_id}.npz"), c) for c in cs.itertuples() if os.path.exists(f"{LB}/contest_{c.contest_id}.npz")]
    if not boards: continue
    ld = lambda g: [tuple(sorted(c)) for c in pickle.load(open(g, "rb"))["cands"]]
    pools = {"s7": ld(f"{G}/genlab_{cid}_7_400_avg.pkl"), "u3": list(dict.fromkeys(sum((ld(f"{G}/genlab_{cid}_{s}_400_avg.pkl") for s in (7, 11, 13)), []))), "x1200": ld(g12)}
    for V, L in pools.items():
        A = np.array([sum(P[i]["act"] for i in c) for c in L]); T = tot(L, Mss); k3 = T.mean(0) + 3 * T.std(0); a = A[select(L, k3, 50)[0:40:2]]
        ix = np.arange(20)
        for arm, sel in (("live20", ix), ("t3x4+8", np.r_[np.tile(ix[:3], 4), ix[3:11]])):
            for b, c in boards:
                p = prize(a[sel], b["pts"], b["pay"]); rows.append(dict(date=lab["date"], yr=lab["date"][:4], cid=c.contest_id, pool=V, arm=arm, cost=60.0, prize=float(p.sum()), maxp=float(p.max())))
    print(lab["date"], flush=True)
d = pd.DataFrame(rows); d.to_pickle(f"{C}/t400.pkl")
for (pool, arm), g in d.groupby(["pool", "arm"]):
    print(f"{pool:6} {arm:7} " + " | ".join(f"{y}: ROI {h.prize.sum()/h.cost.sum()-1:+.1%} trim {(h.prize.sum()-h.maxp.nlargest(2).sum())/h.cost.sum()-1:+.1%} (rooms {len(h)})" for y, h in g.groupby("yr")))
