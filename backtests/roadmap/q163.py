"""Q163: freshest (12:45pm) vs 7am props, 2025, the 4 Sundays where both exist (core markets in both files). Props -> DK-style
projection (RM33/RM45 formula), same players in both, vs actual PPR points (nflverse stats_player_week_2025; DK bonuses ignored,
same for both). Corr, MAE, and top-scorer capture (share of each slate's real top-24 who are in the props top-24)."""
import os, re, numpy as np, pandas as pd
D = "data/props_hist"; nm = lambda s: re.sub(r"[^a-z]", "", re.sub(r"\b(jr|sr|ii|iii|iv)\b\.?", "", str(s).lower()))
def pp(f):
    d = pd.read_csv(f"{D}/{f}"); d = d[d.player.notna()]; d["date"] = (pd.to_datetime(d.commence_time) - pd.Timedelta(hours=5)).dt.strftime("%Y-%m-%d")
    L = d[d.label == "Over"].groupby(["date", "player", "market"]).point.median().unstack()
    td = d[(d.market == "player_anytime_td") & (d.label == "Yes")].copy(); td["p"] = np.where(td.price > 0, 100 / (td.price + 100), -td.price / (-td.price + 100)) * .92
    L = L.join(td.groupby(["date", "player"]).p.mean(), how="outer").fillna(0); g = lambda c: L[c] if c in L else 0
    L["pp"] = g("player_pass_yds") * .04 + g("player_pass_tds") * 4 + g("player_rush_yds") * .1 + g("player_receptions") + g("player_reception_yds") * .1 + L["p"] * 6
    L = L.reset_index(); L["k"] = L.player.map(nm); return L.groupby(["date", "k"]).pp.max()
late = pp("props_2025_1245pm_core_4wks.csv.gz"); early = pp("props_2025_7am_core.csv.gz")
S = pd.read_csv("/home/user/ext/spw2025.csv.gz", low_memory=False); S = S[S.season_type == "REG"]
gm = pd.read_csv("/home/user/ext/games.csv"); gm = gm[gm.season == 2025][["game_id", "gameday"]]; S = S.merge(gm, on="game_id")
S["k"] = S.player_display_name.map(nm); A = S.groupby(["gameday", "k"]).fantasy_points_ppr.sum(); A.index.names = ["date", "k"]
J = pd.concat([early.rename("e"), late.rename("l"), A.rename("a")], axis=1, join="inner").reset_index()
J = J[J.date.isin(late.index.get_level_values(0).unique())]
print("dates", sorted(J.date.unique()), "players", len(J))
for c in ("e", "l"):
    cap = np.mean([len(set(g.nlargest(24, "a").k) & set(g.nlargest(24, c).k)) / 24 for _, g in J.groupby("date")])
    print(f"{'7am' if c == 'e' else '12:45'}: corr {np.corrcoef(J[c], J.a)[0,1]:.4f}  MAE {np.abs(J[c] - J.a).mean():.3f}  top-24 capture {cap:.3f}")
ch = J[(J.l - J.e).abs() > .5]; print(f"players whose props moved > 0.5 pt: {len(ch)} ({len(ch)/len(J):.1%}); on them corr 7am {np.corrcoef(ch.e, ch.a)[0,1]:.3f} vs 12:45 {np.corrcoef(ch.l, ch.a)[0,1]:.3f}; mean |move| {np.abs(ch.l-ch.e).mean():.2f}; direction right {(np.sign(ch.l-ch.e)==np.sign(ch.a-ch.e)).mean():.2f}")
missing = early.reset_index(); missing = missing[missing.date.isin(J.date.unique())]
gone = set(map(tuple, missing[["date", "k"]].values)) - set(map(tuple, late.reset_index()[["date", "k"]].values))
print(f"players in 7am but not 12:45 (pulled lines, often inactives): {len(gone)}")
g2 = pd.DataFrame(list(gone), columns=["date", "k"]).merge(A.reset_index(), on=["date", "k"], how="left")
e2 = early.reset_index().merge(g2[["date", "k"]], on=["date", "k"])
print(f"  of those: {g2.fantasy_points_ppr.isna().sum()} have no stat line (did not play), median actual of the rest {g2.fantasy_points_ppr.median():.1f} vs their 7am props median {e2.pp.median():.1f}")
