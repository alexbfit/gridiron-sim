import pandas as pd, numpy as np, sys; sys.path.insert(0, "/home/user/work"); from ev import report
sys.path.insert(0, "/home/user/gridiron-sim/jobs"); import props as P
M = pd.read_pickle("/home/user/work/pwf.pkl")
M = M[M.live.notna()].copy()
def L(r, m): return r.lines.get(m, np.nan)
def mk(r, td_mode, bonus, gm):
    ln = P.fill_receiving(r.position, r.lines)
    g = lambda m: ln.get(m, 0.0)
    y = {}
    for m in ("player_pass_yds", "player_rush_yds", "player_reception_yds"):
        v = g(m); gmv = r.get(m + "_gmean")
        if gm and pd.notna(gmv) and v > 0 and 0.6 * v < gmv < 1.6 * v: v = gmv
        y[m] = v
    td = r.td
    tdx = -np.log(1 - min(td, .95)) if td_mode else td
    pts = y["player_pass_yds"] * .04 + g("player_pass_tds") * 4 + y["player_rush_yds"] * .1 + g("player_receptions") + y["player_reception_yds"] * .1 + tdx * 6
    if bonus:
        for m in ("player_pass_yds", "player_rush_yds", "player_reception_yds"):
            p = r.get(m + "_p100")
            if pd.notna(p): pts += 3 * p
    elif g("player_pass_yds") >= 300: pts += 3
    return pts
ARMS = {"raw0": (0, 0, 0), "td": (1, 0, 0), "bon": (0, 1, 0), "gm": (0, 0, 1), "td_bon": (1, 1, 0), "all": (1, 1, 1)}
for a, s in ARMS.items(): M[a] = M.apply(lambda r: mk(r, *s), axis=1)
# calibrate per position on 2024 (linear), apply everywhere
for a in ARMS:
    M[a + "_c"] = np.nan
    for pos in ("QB", "RB", "WR", "TE"):
        tr = M[(M.season == 2024) & (M.position == pos)]
        b, c = np.polyfit(tr[a], tr.dk, 1)
        i = M.position == pos; M.loc[i, a + "_c"] = c + b * M.loc[i, a]
M.to_pickle("/home/user/work/arms.pkl")
pd.set_option("display.width", 250)
cols = ["live", "proj"] + [a + "_c" for a in ARMS]
X = M[M.proj > 0]
R = report(X, cols)
print(R[["season", "n"] + [c + "_wg" for c in cols]].to_string())
print(R[["season", "n"] + [c + "_r" for c in cols]].to_string())
print(R[["season", "n"] + [c + "_mae" for c in cols]].to_string())
# by season, with ladder coverage
print(M.groupby("season")[["player_reception_yds_gmean", "player_rush_yds_gmean"]].apply(lambda d: d.notna().mean()))
