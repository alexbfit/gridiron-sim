"""Q145 (roadmap, game theory): the same 20 in more small contests vs lineups 21-40 in the big room. T3-75 real-Milly lab (31 Sunday
mains 2024-25, gen pools seeds 7/11/13, k3 + 35% kept 50; live 20 = kept[0:40:2], next 20 = kept[1:40:2]). Every real classic
board in the archive on the same slate is a room: our set is merged into the real field (ranks shift, ties split) and paid by the
board's real payouts. Report ROI per room type (fee x cap x size) for the live 20, and for the next 20 in the same room."""
import os, sys, glob, gzip, json, pickle, collections, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from rmlib import select
d = pd.read_csv("/home/user/lb/contests_index.csv", dtype={"contest_id": str})
have = {f.split("_")[1].split(".")[0] for f in os.listdir("/home/user/lb/leaderboards/nfl") if f.endswith(".json.gz")}
d = d[d.contest_id.isin(have) & (d.game_type == "Classic")]
def board(cid):
    z = json.load(gzip.open(f"/home/user/lb/leaderboards/nfl/contest_{cid}.json.gz")); L = z["lineups"]
    pts = np.array([float(l["points"] or 0) for l in L]); pay = np.array([float(l.get("payout") or 0) for l in L])
    return np.sort(pts)[::-1], np.sort(pay)[::-1]
def prize(ours, pts, pay):
    """merge our scores into the field; prize per our entry with ties split; payout curve extended by zeros."""
    allp = np.sort(np.concatenate([pts, ours]))[::-1]; pay = np.concatenate([pay, np.zeros(len(ours) + 5)]); cp = np.concatenate([[0], np.cumsum(pay)])
    above = np.searchsorted(-allp, -ours - .005, side="left"); tie = np.searchsorted(-allp, -ours + .005, side="right") - above
    return (cp[above + tie] - cp[above]) / tie
rows = []
for f in sorted(glob.glob("/home/user/t375b/labs/lab_*.pkl")):
    lab = pickle.load(open(f, "rb")); cid = str(lab["cid"]); P = lab["P"]; keys = list(P); pos_ = {k: j for j, k in enumerate(keys)}
    me = d[d.contest_id == cid]
    if not len(me): continue
    rooms = d[d.slate_id == me.slate_id.iloc[0]]
    X = np.stack([np.asarray(lab["X"][k]["ss"], np.float32) for k in keys]); sets = {}
    for g in sorted(glob.glob(f"/home/user/t375/pools/genlab_{cid}_*_400_avg.pkl")):
        s = int(g.split("_")[-3]); L = [tuple(c) for c in pickle.load(open(g, "rb"))["cands"]]; Lj = np.array([[pos_[i] for i in c] for c in L])
        A = np.array([sum(P[i]["act"] for i in c) for c in L]); T = sum(X[Lj[:, c]] for c in range(9)).T
        kept = select(L, T.mean(0) + 3 * T.std(0), 50); sets[s] = (A[kept[0:40:2]], A[kept[1:40:2]])
    for _, r in rooms.iterrows():
        pts, pay = board(r.contest_id); fee = float(r.entry_fee)
        if fee <= 0 or len(pts) < 100: continue
        for s, (a20, b20) in sets.items():
            for arm, a in (("live20", a20), ("next20", b20), ("both40", np.concatenate([a20, b20]))):
                if len(a) > r.max_per_user: continue
                p = prize(a, pts, pay); rows.append(dict(date=lab["date"], cid=r.contest_id, seed=s, arm=arm, fee=fee, cap=int(r.max_per_user), NF=len(pts),
                                                         prize=p.sum(), cost=fee * len(a), maxp=p.max(), cash=(p > 0).mean(), t1=int((p >= pay[max(0, int(.01 * len(pts)) - 1)]).sum()) if pay[max(0, int(.01 * len(pts)) - 1)] > 0 else 0))
    print(lab["date"], cid, len(rooms), flush=True)
df = pd.DataFrame(rows); df.to_pickle(os.path.join(os.path.dirname(os.path.abspath(__file__)), "q145.pkl"))
