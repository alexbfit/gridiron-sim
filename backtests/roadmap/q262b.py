"""Q241c: out-of-sample 2026 check of self-duplicates in real $3 20-max rooms. Live kept-50 per week/seed (cache/weekly pool_W_seed, seeds 7/11/13),
live 20 = kept[0:40:2]; arms live20 / top10x2 / top5x4 / top4x5 / next5x4. Real boards from the lb archive (2026 Sunday mains), q145 merge-and-pay."""
import os, sys, json, gzip, pickle, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
C = paths.cache("weekly"); LB = "/home/user/lb"
idx = pd.read_csv(f"{LB}/contests_index.csv", dtype={"contest_id": str})
idx = idx[(idx.game_type == "Classic") & idx.slate_name.str.contains("Main") & idx.date.str.startswith("2026-") & (idx.max_per_user == 20) & (idx.entry_fee == 3)]
idx["W"] = ((pd.to_datetime(idx.date) - pd.Timestamp("2026-09-13")).dt.days // 7 + 1)
def prize(ours, pts, pay):
    allp = np.sort(np.concatenate([pts, ours]))[::-1]; pay = np.concatenate([pay, np.zeros(len(ours) + 5)]); cp = np.concatenate([[0], np.cumsum(pay)])
    above = np.searchsorted(-allp, -ours - .005, side="left"); tie = np.searchsorted(-allp, -ours + .005, side="right") - above
    return (cp[above + tie] - cp[above]) / tie
I = np.arange(20); ARMS = {"top4": np.resize(I[:4], 20), "top20": I, "t4x3+8": np.r_[np.tile(I[:4], 3), I[4:12]], "t5x2+10": np.r_[np.tile(I[:5], 2), I[5:15]], "t3x4+8": np.r_[np.tile(I[:3], 4), I[3:11]], "t4x4+4": np.r_[np.tile(I[:4], 4), I[4:8]], "t2x5+10": np.r_[np.tile(I[:2], 5), I[2:12]]}
rows = []
for _, c in idx.iterrows():
    f = f"{LB}/leaderboards/nfl/contest_{c.contest_id}.json.gz"
    if not os.path.exists(f): continue
    L = json.load(gzip.open(f))["lineups"]; pts = np.sort(np.array([l["points"] or 0 for l in L], float))[::-1]; pay = np.sort(np.array([l["payout"] or 0 for l in L], float))[::-1]
    for seed in (7, 11, 13):
        p = f"{C}/pool_{c.W}_{seed}.pkl"
        if not os.path.exists(p): continue
        b = pickle.load(open(p, "rb")); P = b.get("players") or pickle.load(open(f"{C}/pool_{c.W}_7.pkl", "rb"))["players"]
        sc = np.array([sum(P[i]["act"] or 0 for i in l) for l in b["kept"]])[0:40:2]
        if len(sc) < 20: continue
        for arm, ix in ARMS.items():
            pz = prize(sc[ix], pts, pay); rows.append(dict(W=c.W, seed=seed, cid=c.contest_id, N=len(pts), arm=arm, prize=pz.sum(), cost=60.0))
d = pd.DataFrame(rows); d.to_pickle("/home/user/q182/q262e.pkl"); print("2026 $3 20-max rooms:", d.cid.nunique(), "weeks", sorted(d.W.unique()))
rng = np.random.default_rng(1)
for arm in ARMS:
    g = d[d.arm == arm]; by = g.groupby("W")[["prize", "cost"]].sum(); ws = by.index.values
    bs = np.array([(lambda s: s.prize / s.cost - 1)(by.loc[rng.choice(ws, len(ws))].sum()) for _ in range(1000)])
    print(f"{arm:8} ROI {g.prize.sum()/g.cost.sum()-1:+.1%} (week-boot P>0 {np.mean(bs>0):.2f}) sets>0 {np.mean(g.prize>g.cost):.2f}")
x = d[d.W != 8]; print("without week 8:", {a: f"{x[x.arm==a].prize.sum()/x[x.arm==a].cost.sum()-1:+.0%}" for a in ARMS})
