"""Round 72 (queue Q17): prop line movement 7am -> 12:45pm (2025, the 4 core weeks with both snapshots) vs outcomes.
Consensus line = median Over point across books per player x market. Actuals from nflverse stats_player_week_2025
(argv[1] = path to the csv.gz). For each market: corr(move, actual - 7am line), corr(move, actual - 12:45 line), and the
"boom" rate (actual >= 1.5 x 7am line) for moved up / flat / down."""
import sys, re, unicodedata
import numpy as np, pandas as pd
D = "/home/user/gridiron-sim/data/props_hist"
a = pd.read_csv(f"{D}/props_2025_7am_core.csv.gz"); b = pd.read_csv(f"{D}/props_2025_1245pm_core_4wks.csv.gz")
wk = sorted(b.week.unique()); a = a[a.week.isin(wk)]
def cons(d): d = d[(d.label == "Over") & d.point.notna()]; return d.groupby(["week", "player", "market"]).point.median()
m = pd.concat([cons(a).rename("l7"), cons(b).rename("l12")], axis=1).dropna().reset_index()
st = pd.read_csv(sys.argv[1], low_memory=False); st = st[st.season_type == "REG"]
norm = lambda s: re.sub(r"[^a-z]", "", unicodedata.normalize("NFKD", str(s)).lower().replace(" jr", "").replace(" sr", "").replace(" iii", "").replace(" ii", ""))
st["k"] = st.player_display_name.map(norm); m["k"] = m.player.map(norm)
col = {"player_pass_yds": "passing_yards", "player_pass_tds": "passing_tds", "player_rush_yds": "rushing_yards", "player_reception_yds": "receiving_yards", "player_receptions": "receptions"}
print("weeks", wk, "pairs", len(m))
for mk, c in col.items():
    x = m[m.market == mk].merge(st[["week", "k", c]], on=["week", "k"]).dropna()
    if len(x) < 30: continue
    mv = x.l12 - x.l7; sd = mv.std(); up = mv > .5 * sd if sd > 0 else mv > 0; dn = mv < -.5 * sd if sd > 0 else mv < 0
    r7 = np.corrcoef(mv, x[c] - x.l7)[0, 1]; r12 = np.corrcoef(mv, x[c] - x.l12)[0, 1]
    boom = x[c] >= 1.5 * x.l7.clip(lower=.5)
    print(f"{mk:22} n {len(x):4} moved {int((mv != 0).sum()):4} | corr(move, actual-7am) {r7:+.3f} corr(move, actual-12:45) {r12:+.3f} | boom up {boom[up].mean():.2f} (n {up.sum()}) flat {boom[~up & ~dn].mean():.2f} down {boom[dn].mean():.2f} (n {dn.sum()})")
