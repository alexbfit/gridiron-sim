"""Q208 (roadmap, game theory): Showdown room selection on real 2024 archive boards. The archive only holds two room types:
$3 20-max Play-Action (1K-79K) and $0.50 150-max mini-MAX (5K-143K). Uses q190 (near97 live rule, min-uniq 1) results, both draw halves,
joined to the lb contests_index for fees/caps. Metrics per entry: ROI (prize/fees - 1), trimmed ROI (top prize capped at 20x room median
payout-per-entry... simpler: drop each contest's single biggest prize), cash rate proxy (prize>0 share via top1), solo top-3."""
import pickle, pandas as pd, numpy as np, os
C = "/home/user/gridiron-sim/backtests/cache/sabersim"
d = pd.read_csv("/home/user/lb/contests_index.csv", dtype={"contest_id": str}); d = d[d.game_type.str.contains("Showdown", na=False)]
rows = []
for half in "ab":
    r = pickle.load(open(f"{C}/q190_ours+{half}.pkl", "rb"))
    for arm in ("150 b0", "20 b0", "3 b0"):
        for x in r[arm]: rows.append(dict(x, half=half, n=int(arm.split()[0])))
df = pd.DataFrame(rows).merge(d[["contest_id", "entry_fee", "max_per_user", "entries", "prize_pool"]], left_on="cid", right_on="contest_id")
df = df[df.n <= df.max_per_user]
df["fees"] = df.entry_fee * df.n; df["sz"] = pd.cut(df.NF, [0, 2500, 6000, 15000, 50000, 1e6], labels=["<2.5K", "2.5-6K", "6-15K", "15-50K", "50K+"])
df["room"] = np.where(df.max_per_user == 150, "150max $0.5", "20max $3")
def summ(g):
    return pd.Series(dict(contests=len(g) // 2, roi=g.prize.sum() / g.fees.sum() - 1, roi_med=(g.prize / g.fees - 1).median(),
                          roi_trim=(g.prize.sum() - g.groupby("half").prize.max().sum()) / g.fees.sum() - 1,
                          top1_per_entry=(g.top1 / g.n).mean(), solo3_rate=g.solo3.mean(), rake=1 - (g.prize_pool / (g.entries * g.entry_fee)).mean()))
pd.set_option("display.width", 200)
for n in (150, 20, 3):
    s = df[df.n == n]
    print(f"\n== n {n} by room"); print(s.groupby("room").apply(summ).round(3))
    print(f"-- n {n} by room x size"); print(s.groupby(["room", "sz"], observed=True).apply(summ).round(3))
# paired: same game, both room types
print("\n== paired same-game (n 20)")
s = df[df.n == 20]; gg = s.groupby("g").room.nunique(); s = s[s.g.isin(gg[gg == 2].index)]
print(s.groupby("room").apply(summ).round(3))
