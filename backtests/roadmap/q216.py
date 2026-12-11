"""Q216 (roadmap, game theory): does shark density pick rooms? Sharks = 2024 users with >= 300 classic Main-slate GPP entries and
top-1% rate >= 2x base (Q188 rule). For 2025 rooms on the t375 Sundays (q145.pkl): shark share of entries; our live 20's ROI, cash and
top-1% rate by shark-share tercile, within $3 20-max and overall. Only aggregates are kept."""
import os, json, gzip, numpy as np, pandas as pd
LB = "/home/user/lb"; idx = pd.read_csv(f"{LB}/contests_index.csv", dtype={"contest_id": str})
idx = idx[(idx.game_type == "Classic") & idx.slate_name.str.contains("Main")]
season = lambda d: int(d[:4]) if int(d[5:7]) >= 8 else int(d[:4]) - 1
parts = []
for c in idx.itertuples():
    f = f"{LB}/leaderboards/nfl/contest_{c.contest_id}.json.gz"
    if not os.path.exists(f) or season(c.date) != 2024: continue
    L = pd.DataFrame(json.load(gzip.open(f))["lineups"], columns=["username", "rank"]); N = len(L); L["rank"] = L["rank"].fillna(N)
    parts.append(L.assign(t1=L["rank"] <= .01 * N).groupby("username").agg(n=("rank", "size"), t1=("t1", "sum")))
U = pd.concat(parts).groupby(level=0).sum(); sharks = set(U[(U.n >= 300) & (U.t1 / U.n >= .02)].index)
print(f"2024 users {len(U)}, sharks {len(sharks)}")
q = pd.read_pickle("q145.pkl"); q = q[(q.arm == "live20") & (q.date.str[:4] == "2025")]; sh = {}
for cid in q.cid.unique():
    L = pd.DataFrame(json.load(gzip.open(f"{LB}/leaderboards/nfl/contest_{cid}.json.gz"))["lineups"], columns=["username", "rank", "payout"])
    s = L.username.isin(sharks); N = len(L); L["rank"] = L["rank"].fillna(N)
    sh[cid] = dict(share=s.mean(), shark_t1=((L["rank"] <= .01 * N) & s).sum() / max(1, (.01 * N)))
q = q.join(pd.DataFrame(sh).T, on="cid"); q["b"] = pd.qcut(q.share, 3, labels=["low", "mid", "high"])
print(q.groupby("b", observed=True).share.agg(["min", "max"]).round(3).to_string())
def st(g): return pd.Series(dict(rooms=g.cid.nunique(), roi=g.prize.sum() / g.cost.sum() - 1, cash=g.cash.mean(), shark_share_of_top1=g.shark_t1.mean()))
print("\nall 2025 rooms:\n", q.groupby("b", observed=True).apply(st).round(3).to_string())
x = q[(q.cap == 20) & (q.fee == 3)]; x = x.assign(b=pd.qcut(x.share, 3, labels=["low", "mid", "high"]))
print("\n$3 20-max rooms:\n", x.groupby("b", observed=True).apply(st).round(3).to_string())
print("\ncorr(shark share, room ROI per room):", round(q.groupby("cid").apply(lambda g: g.prize.sum() / g.cost.sum()).corr(q.groupby("cid").share.first(), method="spearman"), 3))
