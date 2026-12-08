"""RM46: contest size / type on REAL 2026 fields. Our kept-50 lineups (pool_W_seed, live rules) are scored on real points
and dropped into every real DK classic Main-slate GPP SaberSim archived for that Sunday (full leaderboards with payouts).
Entry plans: SE = kept[0]; E3 = kept[0:6:2]; E20 = kept[0:40:2] (live Sunday plan); E50 = all kept (150-max only).
Rank = 1 + #field lineups with more points (ties share the payout at that rank). Single-lineup insertion approximation.
Reports per-dollar ROI, cash rate, top-1% hit rate by contest bucket and field-size bucket."""
import os, sys, json, gzip, pickle
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
C = paths.cache("weekly"); LB = "/home/user/lb"
idx = pd.read_csv(f"{LB}/contests_index.csv")
idx = idx[(idx.game_type == "Classic") & idx.slate_name.str.contains("Main") & idx.date.str.startswith("2026-")]
idx["W"] = ((pd.to_datetime(idx.date) - pd.Timestamp("2026-09-13")).dt.days // 7 + 1)
idx = idx[idx.W.between(1, 18)]
PLANS = {"SE": slice(0, 1), "E3": slice(0, 6, 2), "E20": slice(0, 40, 2), "E50": slice(0, 50)}
rows = []
for _, c in idx.iterrows():
    f = f"{LB}/leaderboards/nfl/contest_{c.contest_id}.json.gz"
    if not os.path.exists(f): continue
    L = json.load(gzip.open(f))["lineups"]
    pts = np.array([l["points"] or 0 for l in L], float); pay = np.array([l["payout"] or 0 for l in L], float)
    o = np.argsort(-pts); pts, pay = pts[o], pay[o]; N = len(pts); fs = -pts
    for seed in (7, 11, 13):
        p = f"{C}/pool_{c.W}_{seed}.pkl"
        if not os.path.exists(p): continue
        b = pickle.load(open(p, "rb")); P = b.get("players") or pickle.load(open(f"{C}/pool_{c.W}_7.pkl", "rb"))["players"]
        sc = np.array([sum(P[i]["act"] or 0 for i in l) for l in b["kept"]])
        for plan, sl in PLANS.items():
            s = sc[sl]
            if len(s) > c.max_per_user: continue
            r = np.searchsorted(fs, -s, "left")  # field lineups strictly ahead
            w = pay[np.clip(r, 0, N - 1)]
            rows.append(dict(W=c.W, seed=seed, cid=c.contest_id, name=c["name"], N=N, fee=c.entry_fee, maxu=c.max_per_user,
                             bucket=c.contest_bucket, plan=plan, k=len(s), cost=len(s) * c.entry_fee, win=w.sum(),
                             cash=(w > 0).mean(), top1=(r < 0.01 * N).mean(), best_pct=r.min() / N, rake=1 - c.prize_pool / (N * c.entry_fee)))
d = pd.DataFrame(rows); d.to_pickle(os.path.join(os.path.dirname(__file__), "rm46.pkl"))
d["size"] = pd.cut(d.N, [0, 5000, 50000, 150000, 1e7], labels=["<5K", "5-50K", "50-150K", "150K+"])
print("contests", d.cid.nunique(), "weeks", sorted(d.W.unique()))
def agg(g):
    return pd.Series(dict(n=len(g), cost=g.cost.sum(), roi=g.win.sum() / g.cost.sum() - 1, med_roi=(g.win / g.cost - 1).median(),
                          cash=g.cash.mean(), top1=g.top1.mean(), best_pct=g.best_pct.median(), rake=g.rake.mean()))
pd.set_option("display.width", 200)
for key in (["plan", "size"], ["plan", "bucket"]):
    print(d.groupby(key, observed=True).apply(agg).round(3).to_string()); print()
print("per-week ROI, E20, by size"); print(d[d.plan == "E20"].groupby(["W", "size"], observed=True).apply(lambda g: g.win.sum() / g.cost.sum() - 1).unstack().round(2).to_string())
print("\nROI excluding each week's single best contest-win (E20):")
e = d[d.plan == "E20"]
for s, g in e.groupby("size", observed=True):
    t = g.sort_values("win"); print(s, round(t.win.iloc[:-1].sum() / t.cost.iloc[:-1].sum() - 1, 3), "max win", t.win.max(), t.name.iloc[-1][:40])
