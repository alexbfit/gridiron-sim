"""Q188 (game theory): sharks on the real boards (usernames are public DK handles in the archive; only aggregates are kept).
All archived classic Main-slate GPP boards, seasons 2024 (Aug-Feb) and 2025. Per user per season: entries, cost, prize, top-1% count.
Sharks = 2024 users with >= 300 entries and top-1% rate >= 2x the 1% base. Checks on 2025: (1) persistence of top-1% rate,
(2) sharks' share of entries vs of top-0.1% / top-1% finishes, (3) their lineups' traits vs the field (dupes, salary used, stack type)."""
import os, json, gzip, collections, numpy as np, pandas as pd
LB = "/home/user/lb"; idx = pd.read_csv(f"{LB}/contests_index.csv")
idx = idx[(idx.game_type == "Classic") & idx.slate_name.str.contains("Main")]
season = lambda d: int(d[:4]) if int(d[5:7]) >= 8 else int(d[:4]) - 1
parts = []; traits = []; k = 0
for c in idx.itertuples():
    f = f"{LB}/leaderboards/nfl/contest_{c.contest_id}.json.gz"
    if not os.path.exists(f): continue
    y = season(c.date)
    if y not in (2024, 2025): continue
    L = pd.DataFrame(json.load(gzip.open(f))["lineups"], columns=["username", "rank", "payout", "sim_dupes", "salary", "stack_types"]); N = len(L)
    L["rank"] = L["rank"].fillna(N); L["payout"] = L["payout"].fillna(0); L["t1"] = L["rank"] <= .01 * N; L["t01"] = L["rank"] <= .001 * N
    G = L.groupby("username").agg(n=("rank", "size"), prize=("payout", "sum"), t1=("t1", "sum"), t01=("t01", "sum")); G["cost"] = G.n * c.entry_fee
    parts.append(G.reset_index().assign(yr=y))
    if y == 2025: traits.append(L.assign(pct=L["rank"] / N, stack=L.stack_types.astype(str))[["username", "pct", "sim_dupes", "salary", "stack"]])
    k += 1
    if k % 100 == 0: print("boards", k, flush=True)
D = pd.concat(parts).groupby(["yr", "username"])[["n", "cost", "prize", "t1", "t01"]].sum().reset_index().rename(columns={"username": "user"})
a = D[D.yr == 2024].set_index("user"); b = D[D.yr == 2025].set_index("user")
sharks = set(a[(a.n >= 300) & (a.t1 / a.n >= .02)].index); print(f"2024 users {len(a)}, sharks {len(sharks)} holding {a.loc[list(sharks)].n.sum()/a.n.sum():.1%} of 2024 entries")
both = a.join(b, lsuffix="24", rsuffix="25", how="inner"); both = both[(both.n24 >= 100) & (both.n25 >= 100)]
print(f"persistence (users with 100+ entries both years, n={len(both)}): corr of top-1% rate {np.corrcoef(both.t124/both.n24, both.t125/both.n25)[0,1]:.3f}; ROI corr {np.corrcoef(both.prize24/both.cost24, both.prize25/both.cost25)[0,1]:.3f}")
q = both.t124 / both.n24; top = both[q >= q.quantile(.9)]; rest = both[q < q.quantile(.5)]
print(f"  2024 top-decile users -> 2025 top-1% rate {top.t125.sum()/top.n25.sum():.3%}, ROI {top.prize25.sum()/top.cost25.sum()-1:+.2f}; bottom half -> {rest.t125.sum()/rest.n25.sum():.3%}, ROI {rest.prize25.sum()/rest.cost25.sum()-1:+.2f}")
s25 = b[b.index.isin(sharks)]
print(f"2025: sharks {len(s25)} active, entry share {s25.n.sum()/b.n.sum():.1%}, top-1% share {s25.t1.sum()/b.t1.sum():.1%}, top-0.1% share {s25.t01.sum()/b.t01.sum():.1%}, ROI {s25.prize.sum()/s25.cost.sum()-1:+.2f} vs field {b.prize.sum()/b.cost.sum()-1:+.2f}")
T = pd.concat(traits); T["shark"] = T.username.isin(sharks); T = T.rename(columns={"sim_dupes": "dupes", "salary": "sal"})
print("2025 lineup traits, sharks vs rest:"); print(T.groupby("shark").agg(n=("pct", "size"), med_pct=("pct", "median"), dupes=("dupes", "mean"), sal=("sal", "mean")).round(3).to_string())
print("stack types (top 6) share:"); print(T.groupby("shark").stack.value_counts(normalize=True).groupby(level=0).head(6).round(3).to_string())
