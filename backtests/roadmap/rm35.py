"""RM35 (Q107): re-test three 'waiting' matchup findings on more seasons. Residual = actual DK - projection:
2024-25 props-DK (RM33 method, 7am Sunday main slates) and 2026 builder blend (pool weeks 3-13).
 S1 soft defense vs position (schedule-adjusted): for the opponent defense, trailing mean over prior weeks (min 3) of
    (DK allowed to that position - the opposing offense's own season-to-date mean at that position). Top quartile = soft.
 S2 bottom quartile (hard) of the same metric: fade.
 S3 East-coast team (ET home) away in a late game (kickoff >= 16:00 ET) at a Pacific/Mountain home team.
Effect = mean residual in the group minus the rest, +/- se, per season, for WR/TE/RB (S1/S2) and all skill (S3).
argv: games.csv, nflverse stats dir."""
import os, sys, re, pickle, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
G, SD = sys.argv[1], sys.argv[2]; C = paths.cache("weekly")
nm = lambda s: re.sub(r"[^a-z]", "", re.sub(r"\b(jr|sr|ii|iii|iv)\b\.?", "", str(s).lower()))
EAST = {"ATL", "BAL", "BUF", "CAR", "CIN", "CLE", "DET", "IND", "JAX", "MIA", "NE", "NYG", "NYJ", "PHI", "PIT", "TB", "WAS"}
WEST = {"ARI", "DEN", "LA", "LAR", "LAC", "LV", "SEA", "SF"}
gm = pd.read_csv(G); gm = gm[gm.game_type == "REG"]
def dk(s):
    f = lambda c: s[c].fillna(0)
    return (f("passing_yards") * .04 + f("passing_tds") * 4 - f("passing_interceptions") + f("rushing_yards") * .1 + f("rushing_tds") * 6 + f("receptions") + f("receiving_yards") * .1 + f("receiving_tds") * 6
            + 3 * (f("passing_yards") >= 300) + 3 * (f("rushing_yards") >= 100) + 3 * (f("receiving_yards") >= 100))
def stats(y):
    if y == 2026: return None
    s = pd.read_csv(f"{SD}/stats_{y}.csv.gz", low_memory=False); s = s[s.season_type == "REG"].copy(); s["act"] = dk(s); s["k"] = s.player_display_name.map(nm); return s
def matchup(s):
    """(def team, week, pos) -> trailing schedule-adjusted DK allowed (prior weeks only)."""
    tp = s[s.position.isin(["RB", "WR", "TE"])].groupby(["team", "opponent_team", "week", "position"]).act.sum().reset_index()
    out = {}
    for pos in ("RB", "WR", "TE"):
        x = tp[tp.position == pos]
        for w in range(2, 19):
            prior = x[x.week < w]
            if prior.empty: continue
            offm = prior.groupby("team").act.mean()
            adj = prior.assign(a=prior.act - prior.team.map(offm)).groupby("opponent_team").a.agg(["mean", "size"])
            for d, r in adj.iterrows():
                if r["size"] >= 3: out[(d, w, pos)] = r["mean"]
    return out
def late_west(y):
    g = gm[gm.season == y]; o = set()
    for r in g.itertuples():
        if isinstance(r.gametime, str) and r.gametime >= "16:00" and r.home_team in WEST and r.away_team in EAST: o.add((r.away_team, r.week))
    return o
rows = []
for y in (2024, 2025):
    fs = ["props_2024_7am_full.csv.gz"] if y == 2024 else ["props_2025_7am_core.csv.gz"]
    d = pd.concat([pd.read_csv(f"data/props_hist/{f}") for f in fs]); d = d[d.player.notna()]
    L = d[d.label == "Over"].groupby(["week", "player", "market"]).point.median().unstack()
    td = d[(d.market == "player_anytime_td") & (d.label == "Yes")].copy(); td["p"] = np.where(td.price > 0, 100 / (td.price + 100), -td.price / (-td.price + 100)) * .92
    L = L.join(td.groupby(["week", "player"]).p.mean(), how="inner").fillna(0); g = lambda c: L[c] if c in L else 0
    L["proj"] = g("player_pass_yds") * .04 + g("player_pass_tds") * 4 + g("player_rush_yds") * .1 + g("player_receptions") + g("player_reception_yds") * .1 + L["p"] * 6
    L = L.reset_index(); L["k"] = L.player.map(nm); s = stats(y); M = matchup(s); LW = late_west(y)
    m = L.merge(s[["week", "k", "position", "team", "opponent_team", "act"]], on=["week", "k"])
    for r in m.itertuples():
        if r.proj < 3 or r.position not in ("QB", "RB", "WR", "TE"): continue
        rows.append((y, r.week, r.position, r.act - r.proj, M.get((r.opponent_team, r.week, r.position)), (r.team, r.week) in LW))
# 2026: matchup metric from Supabase is not cached here; use the pools + nflverse-free approach: build allowed-DK from pool actuals
LW = late_west(2026); al = []
pools = {W: pickle.load(open(f"{C}/pool_{W}_7.pkl", "rb"))["players"] for W in range(3, 14)}
for W, P in pools.items():
    for p in P.values():
        if p["pos"] in ("RB", "WR", "TE") and p["act"] is not None: al.append((p["team"], p["opp"], W, p["pos"], p["act"]))
A = pd.DataFrame(al, columns=["team", "opponent_team", "week", "position", "act"]); M26 = matchup(A)
for W, P in pools.items():
    for p in P.values():
        if p["pos"] not in ("QB", "RB", "WR", "TE") or not p["proj"] or p["proj"] < 3 or p["act"] is None: continue
        rows.append((2026, W, p["pos"], p["act"] - p["proj"], M26.get((p["opp"], W, p["pos"])), (p["team"], W) in LW))
D = pd.DataFrame(rows, columns=["season", "week", "pos", "res", "mu", "lw"])
print("n by season", D.groupby("season").size().to_dict(), " (2026 matchup metric uses pool players only: main-slate players, partial)")
def eff(x, m):
    a, b = x.res[m], x.res[~m]
    return f"{a.mean() - b.mean():+.2f} ± {np.sqrt(a.var() / max(len(a), 1) + b.var() / len(b)):.2f} (n {len(a)})"
for y in (2024, 2025, 2026):
    x = D[(D.season == y) & D.pos.isin(["RB", "WR", "TE"]) & D.mu.notna()]
    for pos in ("WR", "TE", "RB"):
        z = x[x.pos == pos]
        if len(z) < 40: continue
        q = z.mu.quantile([.25, .75]).values
        print(f"{y} {pos}: S1 soft (top 25%) {eff(z, z.mu >= q[1])} | S2 hard (bottom 25%) {eff(z, z.mu <= q[0])}")
    z = D[(D.season == y) & D.pos.isin(["QB", "RB", "WR", "TE"])]
    print(f"{y} S3 East team late out West: {eff(z, z.lw)}")
x = D[D.pos.isin(["RB", "WR", "TE"]) & D.mu.notna()]
for pos in ("WR", "TE", "RB"):
    z = x[x.pos == pos]; q = z.groupby("season").mu.transform(lambda v: v.quantile(.75)); q0 = z.groupby("season").mu.transform(lambda v: v.quantile(.25))
    print(f"pooled {pos}: S1 {eff(z, z.mu >= q)} | S2 {eff(z, z.mu <= q0)}")
print(f"pooled S3: {eff(D, D.lw)}")
