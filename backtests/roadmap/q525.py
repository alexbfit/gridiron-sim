"""Q525: is the PA field softer in late-season weeks? Every 2024-25 main-slate $3 20-max board with 100K+ entries (largest per slate):
entries, max-entrant share (entries from users holding 20), shark share (entries whose user's SaberSim sim_roi > 0.1), 1st / 10th score,
and our lab field pct (q540 k3, 3 sets x 5 seeds) by week. Late = weeks 14+ (Dec/Jan)."""
import os, json, gzip, numpy as np, pandas as pd
c = pd.read_csv("/home/user/lb/contests_index.csv"); c = c[(c.sport == "nfl") & (c.game_type == "Classic") & (c.entry_fee == 3) & (c.max_per_user == 20) & c.slate_name.str.contains("Main") & (c.entries >= 100000)]
c = c[c.contest_id.map(lambda x: os.path.exists(f"/home/user/lb/leaderboards/nfl/contest_{x}.json.gz"))].sort_values("entries").groupby("slate_id").tail(1)
rows = []
for r in c.itertuples():
    L = json.load(gzip.open(f"/home/user/lb/leaderboards/nfl/contest_{r.contest_id}.json.gz"))["lineups"]
    u = pd.DataFrame([(l.get("username"), l.get("sim_roi"), float(l.get("points") or 0)) for l in L], columns=["u", "roi", "pts"])
    cnt = u.u.value_counts(); ur = u.groupby("u").roi.mean(); pts = np.sort(u.pts.values)[::-1]
    d = pd.Timestamp(r.date); s0 = pd.Timestamp("2024-09-05" if d.year == 2024 or d.month < 3 and d.year == 2025 else "2025-09-04")
    s0 = pd.Timestamp("2024-09-05") if (d.year == 2024 or (d.year == 2025 and d.month < 3)) else pd.Timestamp("2025-09-04")
    rows.append(dict(date=r.date, season=s0.year, week=(d - s0).days // 7 + 1, n=len(L), maxent=u.u.map(cnt).ge(20).mean(), shark=u.u.map(ur).gt(0.1).mean(), first=pts[0], tenth=pts[9], p1k=pts[999]))
B = pd.DataFrame(rows); B["late"] = B.week >= 14
q = pd.read_pickle("/home/user/q182/q540.pkl"); q = q[(q.arm == "k3") & (q.n >= 100000)].groupby("date").mp.mean()
B["our_pct"] = B.date.map(q)
print(B.groupby(["season", "late"])[["n", "maxent", "shark", "first", "tenth", "our_pct"]].agg(["mean", "count"]).round(3).to_string())
for s, g in B.groupby("season"):
    a, b = g[~g.late], g[g.late]
    print(s, " ".join(f"{k}: {b[k].mean() - a[k].mean():+.3f}" for k in ("n", "maxent", "shark", "our_pct")))
B.to_csv("/home/user/q182/q525.csv", index=False)
