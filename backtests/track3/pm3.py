"""PM3: late Sunday line moves. 2025 has a 12:45 PM snapshot for 4 weeks (props_2025_1245pm_core_4wks). Same live formula at 7 AM vs
12:45 PM on the players present in both; within-slate Spearman vs DK actual by position, and does the move (late - early) predict the
residual of the early number?"""
import sys, numpy as np, pandas as pd
from scipy.stats import spearmanr
sys.path.insert(0, "/home/user/gridiron-sim/jobs"); import props as P  # noqa
from common import norm_name  # noqa
PH = "/home/user/gridiron-sim/data/props_hist/"; ST = pd.read_pickle("/home/user/stk/st.pkl"); ST = ST[ST.season == 2025]
def build(files):
    raw = pd.concat([pd.read_csv(PH + f, dtype={"point": float}) for f in files]); raw = raw[raw.market.str.startswith("player_") & ~raw.market.str.contains("alternate") & raw.player.notna()]; rows = []
    for wk, g in raw.groupby("week"):
        for k, (L, td) in P.collect((r.player, r.market, r.label, r.price, (None if pd.isna(r.point) else r.point), r.bookmaker) for r in g.itertuples()).items(): rows.append(dict(week=int(wk), key=k, L=L, td=td))
    return pd.DataFrame(rows)
E, Lt = build(["props_2025_7am_core.csv.gz"]), build(["props_2025_1245pm_core_4wks.csv.gz"])
D = E.merge(Lt, on=["week", "key"], suffixes=("_e", "_l")).merge(ST[["week", "key", "position", "dk"]].drop_duplicates(["week", "key"]), on=["week", "key"])
def f(pos, L, td): return P.calibrated(pos, P.raw_points(P.fill_receiving(pos, L), td)) if P.complete(pos, L) else np.nan
D["e"] = [f(p, L, t) for p, L, t in zip(D.position, D.L_e, D.td_e)]; D["l"] = [f(p, L, t) for p, L, t in zip(D.position, D.L_l, D.td_l)]; D = D.dropna(subset=["e", "l"])
print("weeks", sorted(D.week.unique()), "n", len(D))
for pos, g in D.groupby("position"):
    se = np.mean([spearmanr(h.e, h.dk)[0] for _, h in g.groupby("week") if len(h) > 8]); sl = np.mean([spearmanr(h.l, h.dk)[0] for _, h in g.groupby("week") if len(h) > 8])
    mv = g.l - g.e; print(pos, len(g), f"early r {se:.3f} late r {sl:.3f} | |move| mean {mv.abs().mean():.2f}, corr(move, dk-early) {np.corrcoef(mv, g.dk - g.e)[0, 1]:.3f}")
