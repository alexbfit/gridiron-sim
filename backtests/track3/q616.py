"""Q616 first check (Alex 12/10): does the offensive line's pass-protection vs the opponent's pass rush predict QB variance / QB-WR1 stack
correlation beyond spread and total? Proxy (public, as-of): team sack rate allowed (sacks / (att + sacks)) over prior weeks of the season, and the
opponent defense's sack rate generated, both shrunk toward the league rate with 150 pseudo dropbacks. gap = protection (allowed) + opp rush
(generated) - 2 x league (>0 = bad line vs good rush). Outcome per team-game (REG, wk >= 4): primary QB PPR points; resid = QB - (a + b implied),
fit on 2024. Tests: (1) mean: resid ~ gap; (2) variance: |resid| ~ implied + |spread| (+ gap); (3) stack: zQB*zWR1 ~ gap, WR1 = team's season-to-date
targets leader. Fit 2024, hold out 2025 and 2026."""
import numpy as np, pandas as pd, statsmodels.formula.api as smf
B = "/home/user/gridiron-sim/backtests/cache"
G = pd.read_csv("https://raw.githubusercontent.com/nflverse/nfldata/master/data/games.csv"); G = G[(G.game_type == "REG") & G.season.isin([2024, 2025, 2026])]
lines = pd.concat([G.assign(team=G.home_team, opp=G.away_team, implied=(G.total_line + G.spread_line) / 2, spr=G.spread_line)[["season", "week", "team", "opp", "implied", "spr", "total_line"]],
                   G.assign(team=G.away_team, opp=G.home_team, implied=(G.total_line - G.spread_line) / 2, spr=-G.spread_line)[["season", "week", "team", "opp", "implied", "spr", "total_line"]]])
rows = []
for y in (2024, 2025, 2026):
    d = pd.read_csv(f"{B}/ps{y}w.csv", low_memory=False); d = d[d.season_type == "REG"]
    q = d[d.position == "QB"].groupby(["week", "team", "opponent_team"])[["attempts", "sacks_suffered"]].sum().reset_index()
    q["db"] = q.attempts + q.sacks_suffered
    qb = d[d.position == "QB"].sort_values("attempts").groupby(["week", "team"]).tail(1)[["week", "team", "player_display_name", "fantasy_points_ppr"]].rename(columns={"fantasy_points_ppr": "qb"})
    wr = d[d.position.isin(["WR", "TE"])].copy(); wr["cum"] = wr.sort_values("week").groupby(["player_id"]).targets.cumsum() - wr.targets
    lead = wr.sort_values(["week", "team", "cum"]).groupby(["week", "team"]).tail(1)[["week", "team", "fantasy_points_ppr", "position"]].rename(columns={"fantasy_points_ppr": "wr1", "position": "wr1pos"})
    for w in range(4, int(q.week.max()) + 1):
        p = q[q.week < w]; lg = p.sacks_suffered.sum() / p.db.sum()
        off = p.groupby("team")[["sacks_suffered", "db"]].sum(); dfn = p.groupby("opponent_team")[["sacks_suffered", "db"]].sum()
        offr = (off.sacks_suffered + 150 * lg) / (off.db + 150); defr = (dfn.sacks_suffered + 150 * lg) / (dfn.db + 150)
        cur = q[q.week == w]
        for _, r in cur.iterrows():
            rows.append(dict(season=y, week=w, team=r.team, opp=r.opponent_team, prot=offr.get(r.team, lg) - lg, rush=defr.get(r.opponent_team, lg) - lg))
    R = pd.DataFrame([x for x in rows if x["season"] == y])
    rows_y = R.merge(qb, on=["week", "team"]).merge(lead, on=["week", "team"], how="left")
    rows = [x for x in rows if x["season"] != y] + rows_y.to_dict("records")
D = pd.DataFrame(rows).merge(lines, on=["season", "week", "team", "opp"]); D["gap"] = D.prot + D.rush; D["aspr"] = D.spr.abs()
fit = smf.ols("qb ~ implied", D[D.season == 2024]).fit(); D["res"] = D.qb - fit.predict(D)
D["ares"] = D.res.abs()
fw = smf.ols("wr1 ~ implied", D[D.season == 2024].dropna(subset=["wr1"])).fit(); D["wres"] = D.wr1 - fw.predict(D)
for c in ("res", "wres"): D["z" + c] = D[c] / D[D.season == 2024][c].std()
D["prod"] = D.zres * D.zwres; D.to_pickle("q616.pkl")
print("n by season", D.groupby("season").size().to_dict(), "gap sd", round(D.gap.std(), 4))
for y in (2024, 2025, 2026):
    s = D[D.season == y]
    m1 = smf.ols("res ~ gap", s).fit(); m2 = smf.ols("ares ~ implied + aspr + gap", s).fit(); m3 = smf.ols("prod ~ gap + implied + aspr", s.dropna(subset=["prod"])).fit()
    print(f"{y}: mean resid~gap b {m1.params.gap:+.1f} (t {m1.tvalues.gap:+.1f}) | |resid|~gap b {m2.params.gap:+.1f} (t {m2.tvalues.gap:+.1f}) | zQB*zWR1~gap b {m3.params.gap:+.2f} (t {m3.tvalues.gap:+.1f}) | n {len(s)}")
# held-out: does a 2024-fit variance model with gap beat the one without on 2025-26 |resid|?
tr = D[D.season == 2024]; te = D[D.season > 2024]
a0 = smf.ols("ares ~ implied + aspr", tr).fit(); a1 = smf.ols("ares ~ implied + aspr + gap", tr).fit()
e0 = ((te.ares - a0.predict(te)) ** 2).mean(); e1 = ((te.ares - a1.predict(te)) ** 2).mean(); print(f"held-out |resid| MSE: base {e0:.2f}, +gap {e1:.2f} ({'better' if e1 < e0 else 'worse'})")
D["gt"] = pd.qcut(D.gap, 3, labels=["good line", "mid", "bad line"])
print(D.groupby(["season", "gt"]).agg(n=("res", "size"), mean_res=("res", "mean"), sd_res=("res", "std"), stack=("prod", "mean")).round(2).to_string())
