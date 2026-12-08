"""RM33 (Q109): props-implied DK points vs the Vegas team total, 2024-25 Sunday main slates (props_hist 7am, nfldata closing
lines, nflverse actuals). Per player: median Over line per market across books (pass yds/tds, rush yds, receptions, rec yds),
anytime TD = mean no-vig-ish prob (implied x 0.92). Players mapped to team via nflverse stats that week (name match).
Per team-game: X = sum of propped players' props-DK, Y = actual DK of the same players, V = Vegas implied team points.
Fit Y ~ X, Y ~ V, Y ~ X + V on 2024, test on 2025. Disagreement: resid of X on V; does it predict Y - fit(V)?
argv: games.csv, nflverse stats dir."""
import sys, re, numpy as np, pandas as pd
G, SD = sys.argv[1], sys.argv[2]
nm = lambda s: re.sub(r"[^a-z]", "", re.sub(r"\b(jr|sr|ii|iii|iv)\b\.?", "", str(s).lower()))
def props(y):
    fs = ["props_2024_7am_full.csv.gz"] if y == 2024 else ["props_2025_7am_core.csv.gz"]
    d = pd.concat([pd.read_csv(f"data/props_hist/{f}") for f in fs]); d = d[d.player.notna()]
    lines = d[d.label == "Over"].groupby(["week", "player", "market"]).point.median().unstack()
    td = d[(d.market == "player_anytime_td") & (d.label == "Yes")].copy()
    td["p"] = np.where(td.price > 0, 100 / (td.price + 100), -td.price / (-td.price + 100)) * .92
    tdp = td.groupby(["week", "player"]).p.mean()
    L = lines.join(tdp, how="outer").fillna(0)
    g = lambda c: L[c] if c in L else 0
    L["dk"] = g("player_pass_yds") * .04 + g("player_pass_tds") * 4 + g("player_rush_yds") * .1 + g("player_receptions") + g("player_reception_yds") * .1 + L["p"] * 6
    L = L.reset_index(); L["k"] = L.player.map(nm); return L[["week", "k", "dk"]]
gm = pd.read_csv(G); gm = gm[gm.game_type == "REG"]
out = []
for y in (2024, 2025):
    s = pd.read_csv(f"{SD}/stats_{y}.csv.gz", low_memory=False); s = s[s.season_type == "REG"].copy()
    f = lambda c: s[c].fillna(0)
    s["act"] = (f("passing_yards") * .04 + f("passing_tds") * 4 - f("passing_interceptions") + f("rushing_yards") * .1 + f("rushing_tds") * 6
                + f("receptions") + f("receiving_yards") * .1 + f("receiving_tds") * 6 + 3 * (f("passing_yards") >= 300) + 3 * (f("rushing_yards") >= 100) + 3 * (f("receiving_yards") >= 100))
    s["k"] = s.player_display_name.map(nm)
    m = props(y).merge(s[["week", "k", "team", "game_id", "act"]], on=["week", "k"], how="inner")
    T = m.groupby(["game_id", "team"]).agg(X=("dk", "sum"), Y=("act", "sum"), n=("dk", "size")).reset_index()
    g2 = gm[gm.season == y][["game_id", "home_team", "away_team", "total_line", "spread_line"]]
    T = T.merge(g2, on="game_id"); T["V"] = np.where(T.team == T.home_team, T.total_line / 2 + T.spread_line / 2, T.total_line / 2 - T.spread_line / 2)
    T["season"] = y; out.append(T); print(f"{y}: matched player-weeks {len(m)}, team-games {len(T)}, players per team {T.n.mean():.1f}")
T = pd.concat(out); tr, te = T.season == 2024, T.season == 2025
def fit(cols, a, b):
    A = np.c_[np.ones(len(T)), T[cols].values]; c, *_ = np.linalg.lstsq(A[a], T.Y.values[a], rcond=None); e = T.Y.values[b] - A[b] @ c; return c, np.sqrt((e ** 2).mean())
for cols in (["X"], ["V"], ["X", "V"]):
    c, r = fit(cols, tr, te); c2, r2 = fit(cols, tr, tr); print(f"Y ~ {'+'.join(cols):4s} fit 2024 coefs {np.round(c,3)}  rmse 2024 {r2:.2f}  2025 {r:.2f}")
for y in (2024, 2025):
    x = T[T.season == y]; print(f"{y} corr(X,Y) {np.corrcoef(x.X,x.Y)[0,1]:.3f} corr(V,Y) {np.corrcoef(x.V,x.Y)[0,1]:.3f} corr(X,V) {np.corrcoef(x.X,x.V)[0,1]:.3f}")
# disagreement: when props and Vegas disagree, which side wins?
b = np.polyfit(T.V[tr], T.X[tr], 1); T["gap"] = T.X - np.polyval(b, T.V)
for y in (2024, 2025):
    x = T[T.season == y]; q = np.quantile(x.gap, [.2, .8])
    for lab, mm in (("props high vs Vegas (top 20%)", x.gap >= q[1]), ("props low vs Vegas (bottom 20%)", x.gap <= q[0]), ("middle", (x.gap > q[0]) & (x.gap < q[1]))):
        z = x[mm]; print(f"  {y} {lab:32s} n {len(z):3d} Y-X {np.mean(z.Y - z.X):+.2f} (se {np.std(z.Y-z.X)/np.sqrt(len(z)):.2f})  gap {z.gap.mean():+.2f}")
