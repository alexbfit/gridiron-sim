"""Q241 + Q246 (roadmap, GT) on real classic boards (T3-75 lab, 2024-25 Sunday mains, gen pools seeds 7/11/13/17/19), built on q145's merge-and-pay.
Q241: in $3 20-max rooms, live 20 (kept[0:40:2] of k3+35% 50) vs self-duplicates: top10 x2, top15 + top5 again, top5 x4 (of the live 20, k3 order).
Q246: mega-chalk players (real Milly own >= 40%, a proxy for SS pre-lock own) get their own exposure cap 0 / 20 / 35 (live) / 60% in the 50-pick;
the live 20 is then kept[0:40:2]; graded in every room type that allows 20."""
import os, sys, glob, gzip, json, pickle, numpy as np, pandas as pd
from multiprocessing import Pool
d = pd.read_csv("/home/user/lb/contests_index.csv", dtype={"contest_id": str})
have = {f.split("_")[1].split(".")[0] for f in os.listdir("/home/user/lb/leaderboards/nfl") if f.endswith(".json.gz")}
d = d[d.contest_id.isin(have) & (d.game_type == "Classic")]
def board(cid):
    z = json.load(gzip.open(f"/home/user/lb/leaderboards/nfl/contest_{cid}.json.gz")); L = z["lineups"]
    pts = np.array([float(l["points"] or 0) for l in L]); pay = np.array([float(l.get("payout") or 0) for l in L]); return np.sort(pts)[::-1], np.sort(pay)[::-1]
def prize(ours, pts, pay):
    allp = np.sort(np.concatenate([pts, ours]))[::-1]; pay = np.concatenate([pay, np.zeros(len(ours) + 5)]); cp = np.concatenate([[0], np.cumsum(pay)])
    above = np.searchsorted(-allp, -ours - .005, side="left"); tie = np.searchsorted(-allp, -ours + .005, side="right") - above
    return (cp[above + tie] - cp[above]) / tie
def selc(cands, score, N, cap=.35, pcap=None):
    capn = np.ceil(cap * N); used, kept = {}, []
    for j in np.argsort(-np.asarray(score)):
        if len(kept) >= N: break
        if all(used.get(i, 0) < (np.ceil(pcap[i] * N) if pcap and i in pcap else capn) for i in cands[j]):
            kept.append(j)
            for i in cands[j]: used[i] = used.get(i, 0) + 1
    return kept
def job(f):
    lab = pickle.load(open(f, "rb")); cid = str(lab["cid"]); P = lab["P"]; keys = list(P); pos_ = {k: j for j, k in enumerate(keys)}; rows = []
    me = d[d.contest_id == cid]
    if not len(me): return rows
    rooms = d[d.slate_id == me.slate_id.iloc[0]]; X = np.stack([np.asarray(lab["X"][k]["ss"], np.float32) for k in keys])
    chalk = [i for i in P if P[i]["own"] == P[i]["own"] and P[i]["own"] >= 40]
    act = lambda i: (P[i].get("act_fix") if P[i].get("act_fix") is not None else P[i]["act"]) or 0
    sets = {}
    for s in (7, 11, 13, 17, 19):
        g = f"/home/user/t375p/pools/genlab_{cid}_{s}_400_avg.pkl"
        if not os.path.exists(g): continue
        L = [tuple(c) for c in pickle.load(open(g, "rb"))["cands"]]; Lj = np.array([[pos_[i] for i in c] for c in L])
        A = np.array([sum(act(i) for i in c) for c in L]); T = sum(X[Lj[:, c]] for c in range(9)).T; k3 = T.mean(0) + 3 * T.std(0)
        kept = selc(L, k3, 50); a = A[kept[0:40:2]]
        sets[(s, "live20")] = a; sets[(s, "top10x2")] = np.concatenate([a[:10], a[:10]]); sets[(s, "top15+5")] = np.concatenate([a[:15], a[:5]]); sets[(s, "top5x4")] = np.tile(a[:5], 4)
        if chalk:
            for cv in (0, .2, .6):
                kc = selc(L, k3, 50, pcap={i: cv for i in chalk}); sets[(s, f"chalk{int(cv*100)}")] = A[kc[0:40:2]]
            sets[(s, "chalk35")] = a
    for _, r in rooms.iterrows():
        if r.max_per_user < 20: continue
        pts, pay = board(r.contest_id); fee = float(r.entry_fee)
        if fee <= 0 or len(pts) < 100: continue
        t1v = pay[max(0, int(.01 * len(pts)) - 1)]
        for (s, arm), a in sets.items():
            if arm in ("top10x2", "top15+5", "top5x4") and not (r.max_per_user == 20 and fee == 3): continue
            p = prize(a, pts, pay); rows.append(dict(date=str(lab["date"]), cid=r.contest_id, seed=s, arm=arm, fee=fee, cap=int(r.max_per_user), NF=len(pts), nchalk=len(chalk),
                                                     prize=p.sum(), cost=fee * len(a), maxp=p.max(), t1=int((p >= t1v).sum()) if t1v > 0 else 0))
    return rows
if __name__ == "__main__":
    rows = []
    with Pool(4) as p:
        for r in p.imap_unordered(job, sorted(glob.glob("/home/user/t375b/labs/lab_*.pkl"))): rows += r
    df = pd.DataFrame(rows); df["yr"] = df.date.str[:4]; df.to_pickle("/home/user/q182/q241.pkl")
    def roi(g, trim=False):
        pz = g.prize - (g.maxp if trim else 0); return pz.sum() / g.cost.sum() - 1
    print("== Q241: $3 20-max rooms (ROI | ROI without each set's single best prize | top-1% hits per set)")
    sub = df[(df.cap == 20) & (df.fee == 3)]
    for arm in ("live20", "top10x2", "top15+5", "top5x4"):
        print(f"{arm:8} " + " | ".join(f"{y}: ROI {roi(g):+.1%} trim {roi(g, True):+.1%} t1 {g.t1.mean():.2f} (sets {len(g)})" for y, g in sub[sub.arm == arm].groupby("yr")))
    print("\n== Q246: slates with a 40%+ owned player; live 20 with that player's cap 0/20/35/60%, all rooms allowing 20, by room type")
    c = df[df.arm.str.startswith("chalk")]; print("slates with chalk:", c.groupby("yr").date.nunique().to_dict())
    for (cap, fee), g0 in c.groupby(["cap", "fee"]):
        if g0.cid.nunique() < 5: continue
        print(f"-- {cap}-max ${fee:g} ({g0.cid.nunique()} rooms)")
        for arm in ("chalk0", "chalk20", "chalk35", "chalk60"):
            g = g0[g0.arm == arm]; print(f"   {arm:8} " + " | ".join(f"{y}: ROI {roi(h):+.1%} trim {roi(h, True):+.1%} t1 {h.t1.mean():.2f}" for y, h in g.groupby("yr")))
