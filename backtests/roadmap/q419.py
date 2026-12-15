"""Q419: concentration depth. Plans (k3 rank indices, 20 entries) in real $3 20-max rooms: 2024-25 main labs (seeds 7-19, SS means, kept-50 rank order) and 2026 live (cache/weekly kept rank order, seeds 7/11/13, our blend). Fit = 2024; hold = 2025 and 2026."""
import os, sys, glob, json, gzip, pickle, numpy as np, pandas as pd
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
from q279 import selc, board, prize, d
R = lambda *a: list(a)
PLANS = {"t3x4+8": [0, 1, 2] * 4 + list(range(3, 11)), "t1x8+12": [0] * 8 + list(range(1, 13)), "t1x6+23x3+8": [0] * 6 + [1, 2] * 3 + list(range(3, 11)),
         "t1x4+23x2+47x2+4": [0] * 4 + [1, 2] * 2 + list(range(3, 7)) * 2 + list(range(7, 11)), "t1x5+15": [0] * 5 + list(range(1, 16)), "t4x5": [0, 1, 2, 3] * 5, "distinct20": list(range(20))}
def job(f):
    lab = pickle.load(open(f, "rb")); cid = str(lab["cid"]); P = lab["P"]; keys = list(P); pos_ = {k: j for j, k in enumerate(keys)}; rows = []
    me = d[d.contest_id == cid]
    if not len(me): return rows
    rooms = d[(d.slate_id == me.slate_id.iloc[0]) & (d.max_per_user == 20) & (d.entry_fee == 3)]; bds = [b for b in (board(c) for c in rooms.contest_id) if len(b[0]) >= 100]
    X = np.stack([np.asarray(lab["X"][k]["ss"], np.float32) for k in keys]); act = lambda i: (P[i].get("act_fix") if P[i].get("act_fix") is not None else P[i]["act"]) or 0
    for s in (7, 11, 13, 17, 19):
        g = f"/home/user/t375p/pools/genlab_{cid}_{s}_400_avg.pkl"
        if not os.path.exists(g): continue
        L = [tuple(c) for c in pickle.load(open(g, "rb"))["cands"]]; Lj = np.array([[pos_[i] for i in c] for c in L])
        A = np.array([sum(act(i) for i in c) for c in L]); T = sum(X[Lj[:, c]] for c in range(9)).T; k3 = T.mean(0) + 3 * T.std(0); k = list(selc(L, k3, 50))
        if len(k) < 20: continue
        for nm, ix in PLANS.items():
            for b in bds: rows.append(dict(yr=str(lab["date"])[:4], date=str(lab["date"]), seed=s, plan=nm, prize=prize(A[[k[i] for i in ix]], *b).sum(), cost=60.0))
    return rows
def live2026():
    C = paths.cache("weekly"); LB = "/home/user/lb"; idx = pd.read_csv(f"{LB}/contests_index.csv", dtype={"contest_id": str})
    idx = idx[(idx.game_type == "Classic") & idx.slate_name.str.contains("Main") & idx.date.str.startswith("2026-") & (idx.max_per_user == 20) & (idx.entry_fee == 3)]
    idx["W"] = ((pd.to_datetime(idx.date) - pd.Timestamp("2026-09-13")).dt.days // 7 + 1); rows = []
    for _, c in idx.iterrows():
        f = f"{LB}/leaderboards/nfl/contest_{c.contest_id}.json.gz"
        if not os.path.exists(f): continue
        Lb = json.load(gzip.open(f))["lineups"]; pts = np.sort(np.array([l["points"] or 0 for l in Lb], float))[::-1]; pay = np.sort(np.array([l["payout"] or 0 for l in Lb], float))[::-1]
        for seed in (7, 11, 13):
            p = f"{C}/pool_{c.W}_{seed}.pkl"
            if not os.path.exists(p): continue
            b = pickle.load(open(p, "rb")); P = b.get("players") or pickle.load(open(f"{C}/pool_{c.W}_7.pkl", "rb"))["players"]
            sc = np.array([sum(P[i]["act"] or 0 for i in l) for l in b["kept"]])
            if len(sc) < 20: continue
            for nm, ix in PLANS.items(): rows.append(dict(yr="2026", date=str(c.W), seed=seed, plan=nm, prize=prize(sc[ix], pts, pay).sum(), cost=60.0))
    return rows
if __name__ == "__main__":
    rows = []
    with Pool(4) as p:
        for r in p.imap_unordered(job, sorted(glob.glob("/home/user/t375b/labs/lab_*.pkl"))): rows += r
    rows += live2026(); df = pd.DataFrame(rows); df.to_pickle("/home/user/q182/q419.pkl")
    for nm in PLANS:
        out = []
        for y in ("2024", "2025", "2026"):
            h = df[(df.plan == nm) & (df.yr == y)]; S = h.groupby("date").agg(p=("prize", "sum"), c=("cost", "sum")); b = S.p.idxmax()
            out.append(f"{y} {S.p.sum()/S.c.sum()-1:+.0%} ({(S.p.sum()-S.p[b])/(S.c.sum()-S.c[b])-1:+.0%})")
        print(f"{nm:17} " + " | ".join(out))
