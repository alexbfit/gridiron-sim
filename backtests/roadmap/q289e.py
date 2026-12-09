"""Q289 2026 hold-out: tails next8 / qb2 / newqb on the live 2026 pools (cache/weekly pool_W_seed, seeds 7/11/13), real $3 20-max boards.
k3 from the pool's 2k matrix over cands + kept (cands with a player missing from the matrix are skipped)."""
import os, sys, json, gzip, pickle, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
from _q264hdr import prize, idx, C, LB
rows = []
for _, c in idx.iterrows():
    f = f"{LB}/leaderboards/nfl/contest_{c.contest_id}.json.gz"
    if not os.path.exists(f): continue
    Lb = json.load(gzip.open(f))["lineups"]; pts = np.sort(np.array([l["points"] or 0 for l in Lb], float))[::-1]; pay = np.sort(np.array([l["payout"] or 0 for l in Lb], float))[::-1]
    for seed in (7, 11, 13):
        p = f"{C}/pool_{c.W}_{seed}.pkl"
        if not os.path.exists(p): continue
        b = pickle.load(open(p, "rb")); P = b.get("players") or pickle.load(open(f"{C}/pool_{c.W}_7.pkl", "rb"))["players"]; M = b.get("matrix") or pickle.load(open(f"{C}/pool_{c.W}_7.pkl", "rb"))["matrix"]
        if len(b["kept"]) < 40: continue
        kept = [tuple(l) for l in b["kept"]]; live = kept[0:40:2]; top = live[:3]
        allc = list(dict.fromkeys(kept + [tuple(l) for l in b["cands"] if all(i in M for i in l)]))
        k3 = {l: (lambda T: T.mean() + 3 * T.std())(sum(np.asarray(M[i], float) for i in l)) if all(i in M for i in l) else -1e9 for l in allc}
        qb = lambda l: next(i for i in l if P[i]["pos"] == "QB")
        tails = {"next8": live[3:11]}
        cnt = {}; [cnt.__setitem__(qb(j), cnt.get(qb(j), 0) + 1) for j in top]; t = []
        for j in kept:
            if j in top or len(t) >= 8: continue
            if cnt.get(qb(j), 0) < 2: t.append(j); cnt[qb(j)] = cnt.get(qb(j), 0) + 1
        tails["qb2"] = t + [j for j in live[3:] if j not in t and j not in top][:8 - len(t)]
        used = {qb(j) for j in top}; best = {}
        for j in sorted(allc, key=lambda l: -k3[l]):
            q = qb(j)
            if q not in used and q not in best: best[q] = j
        t = list(best.values())[:8]; tails["newqb"] = t + [j for j in live[3:] if j not in t][:8 - len(t)]
        A = lambda ls: np.array([sum(P[i]["act"] or 0 for i in l) for l in ls])
        plans = {k: A(list(top) * 4 + list(v)) for k, v in tails.items()}; plans["live20"] = A(live)
        for arm, a in plans.items(): rows.append(dict(W=c.W, seed=seed, cid=c.contest_id, arm=arm, prize=prize(a, pts, pay).sum(), cost=60.0))
d = pd.DataFrame(rows); d.to_pickle("/home/user/q182/q289e.pkl"); print("rooms", d.cid.nunique(), "weeks", sorted(d.W.unique()))
for arm, g in d.groupby("arm"):
    by = g.groupby("W")[["prize", "cost"]].sum(); top_w = by.prize.idxmax()
    print(f"{arm:7} ROI {g.prize.sum()/g.cost.sum()-1:+.1%}  without best week ({top_w}) {(by.prize.sum()-by.prize.max())/(by.cost.sum()-by.cost[top_w])-1:+.1%}")
