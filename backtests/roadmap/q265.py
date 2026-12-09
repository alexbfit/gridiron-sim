"""Q241b robustness: per-entry prizes for the self-dup arms; slate bootstrap, trim = drop all copies of the best unique lineup, more arms.
Old: Q241 + Q246 (roadmap, GT) on real classic boards (T3-75 lab, 2024-25 Sunday mains, gen pools seeds 7/11/13/17/19), built on q145's merge-and-pay.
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
        idx = np.arange(20)
        K = np.array(kept[0:40:2]); Tk = T[:, K]; q = np.quantile(T, .999, axis=1)
        sc = {"k3": -np.arange(20.), "mean": Tk.mean(0), "k2": Tk.mean(0) + 2 * Tk.std(0), "k4": Tk.mean(0) + 4 * Tk.std(0), "p999": (Tk >= q[:, None]).mean(0)}
        qb = [next(i for i in L[j] if P[i]["pos"] == "QB") for j in K]; dq = []
        for j in range(20):
            if qb[j] not in [qb[x] for x in dq]: dq.append(j)
            if len(dq) == 3: break
        for nm_, v in sc.items():
            top3 = list(np.argsort(-v, kind="stable")[:3]) if nm_ != "k3" else [0, 1, 2]
            tail = [j for j in range(20) if j not in top3][:8]; ix = np.r_[np.tile(top3, 4), tail]; sets[(s, nm_)] = (a[ix], ix)
        top3 = dq; tail = [j for j in range(20) if j not in top3][:8]; ix = np.r_[np.tile(top3, 4), tail]; sets[(s, "distQB")] = (a[ix], ix)
        sets[(s, "live20")] = (a, idx)
        if False:
            for cv in (0, .2, .6):
                kc = selc(L, k3, 50, pcap={i: cv for i in chalk}); sets[(s, f"chalk{int(cv*100)}")] = A[kc[0:40:2]]
            sets[(s, "chalk35")] = a
    for _, r in rooms.iterrows():
        if r.max_per_user < 20: continue
        pts, pay = board(r.contest_id); fee = float(r.entry_fee)
        if fee <= 0 or len(pts) < 100: continue
        t1v = pay[max(0, int(.01 * len(pts)) - 1)]
        if not (r.max_per_user == 20 and fee == 3): continue
        for (s, arm), (a, ix) in sets.items():
            p = prize(a, pts, pay); best = ix[np.argmax(p)]
            ties3 = int(sum(((pts > a[k] - .005) & (pts < a[k] + .005)).sum() for k in range(3)))
            rows.append(dict(date=str(lab["date"]), cid=r.contest_id, seed=s, arm=arm, fee=fee, NF=len(pts), ties3=ties3, prize=p.sum(), cost=fee * len(a), trimp=p[ix != best].sum(), t1=int((p >= t1v).sum()) if t1v > 0 else 0))
    return rows
if __name__ == "__main__":
    rows = []
    with Pool(4) as p:
        for r in p.imap_unordered(job, sorted(glob.glob("/home/user/t375b/labs/lab_*.pkl"))): rows += r
    df = pd.DataFrame(rows); df["yr"] = df.date.str[:4]; df.to_pickle("/home/user/q182/q265.pkl")
    rng = np.random.default_rng(1)
    for arm in ["live20", "k3", "mean", "k2", "k4", "p999", "distQB"]:
        out = []
        for y, g in df[df.arm == arm].groupby("yr"):
            by = g.groupby("date")[["prize", "cost", "trimp"]].sum(); ds = by.index.values
            bs = [by.loc[rng.choice(ds, len(ds))].sum() for _ in range(1000)]; bs = np.array([b.prize / b.cost - 1 for b in bs])
            out.append(f"{y}: ROI {g.prize.sum()/g.cost.sum()-1:+.1%} (slate-boot P>0 {np.mean(bs>0):.2f}) trim-best-unique {g.trimp.sum()/g.cost.sum()-1:+.1%} t1/set {g.t1.mean():.2f} sets>0 {np.mean(g.prize>g.cost):.2f}")
        print(f"{arm:8} " + " | ".join(out))
