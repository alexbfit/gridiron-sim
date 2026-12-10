"""Player-week dataset: live props formula, alt-ladder features, nflverse actual + usage, SaberSim proj. 2024, 2025, 2026 wk1-3."""
import sys, glob, gzip, csv, re, pickle
from collections import defaultdict
import numpy as np, pandas as pd
sys.path.insert(0, "/home/user/gridiron-sim/jobs")
import props as P
from common import norm_name
PH = "/home/user/gridiron-sim/data/props_hist/"
FILES = {2024: ["props_2024_7am_full.csv.gz"], 2025: ["props_2025_7am_core.csv.gz", "props_2025_7am_extra.csv.gz"], 2026: ["props_2026_7am_full.csv.gz"]}
TF = {"LA": "LAR", "JAC": "JAX", "WSH": "WAS", "OAK": "LV", "SD": "LAC", "STL": "LAR"}
fix = lambda t: TF.get(t, t)
def dk(d):
    f = lambda c: d[c].fillna(0)
    return (.04*f("passing_yards")+4*f("passing_tds")-f("passing_interceptions")+.1*f("rushing_yards")+6*f("rushing_tds")+f("receptions")
            +.1*f("receiving_yards")+6*f("receiving_tds")-f("sack_fumbles_lost")-f("rushing_fumbles_lost")-f("receiving_fumbles_lost")
            +2*(f("passing_2pt_conversions")+f("rushing_2pt_conversions")+f("receiving_2pt_conversions"))+6*f("special_teams_tds")
            +3*(f("passing_yards")>=300)+3*(f("rushing_yards")>=100)+3*(f("receiving_yards")>=100))
rows = []
for y, fl in FILES.items():
    raw = pd.concat([pd.read_csv(PH+f, dtype={"point": float}) for f in fl])
    raw = raw[raw.market.str.startswith("player_")]
    raw["key"] = raw.player.astype(str).map(norm_name)
    for wk, g in raw.groupby("week"):
        base = g[~g.market.str.contains("alternate")]
        it = ((r.player, r.market, r.label, r.price, (None if pd.isna(r.point) else r.point), r.bookmaker) for r in base.itertuples())
        col = P.collect(it)
        # ladders: (key, market) -> list of (point, implied prob over, book)
        lad = defaultdict(list)
        for r in g.itertuples():
            if pd.isna(r.point) or r.label not in ("Over", "Under"): continue
            m = r.market.replace("_alternate", "")
            lad[(r.key, m)].append((float(r.point), r.label, P.implied(r.price), r.bookmaker, "alternate" in r.market))
        gm = g.groupby("key").agg(home=("home_team", "first"), away=("away_team", "first"), gid=("game_id", "first"), name=("player", "first"))
        for k, (lines, td) in col.items():
            if k not in gm.index: continue
            ladk = {m: lad[(k, m)] for m in ("player_pass_yds", "player_rush_yds", "player_reception_yds", "player_receptions", "player_pass_tds") if (k, m) in lad}
            rows.append(dict(season=y, week=int(wk), key=k, name=gm.loc[k, "name"], gid=gm.loc[k, "gid"], lines=lines, td=td, ladders=ladk))
D = pd.DataFrame(rows)
print("props player-weeks", D.groupby("season").size().to_dict())
# nflverse
ST = []
for y in (2024, 2025, 2026):
    d = pd.read_csv(f"/home/user/ext/spw{y}.csv.gz", low_memory=False)
    d = d[(d.season_type == "REG") & d.position.isin(["QB", "RB", "WR", "TE"])].copy()
    d["team"] = d.team.map(fix); d["opponent_team"] = d.opponent_team.map(fix); d["dk"] = dk(d); d["key"] = d.player_display_name.map(norm_name)
    ST.append(d)
ST = pd.concat(ST, ignore_index=True)
keep = ["season", "week", "key", "player_id", "position", "team", "opponent_team", "dk", "targets", "carries", "receptions", "receiving_yards", "rushing_yards", "passing_yards", "attempts", "target_share", "game_id"]
M = D.merge(ST[keep], on=["season", "week", "key"], how="left")
print("matched to nflverse", M.player_id.notna().groupby(M.season).mean().round(3).to_dict())
M = M[M.player_id.notna()].drop_duplicates(["season", "week", "key"])
# live formula
def live(r):
    pos = r.position
    if not P.complete(pos, r.lines): return np.nan
    ln = P.fill_receiving(pos, r.lines)
    return P.calibrated(pos, P.raw_points(ln, r.td))
M["live"] = M.apply(live, axis=1)
# SaberSim main slate proj
SS = "/home/user/ss/backtests/fields/sabersim/nfl/players/"
G = pd.read_csv("/home/user/ext/games.csv"); G = G[G.game_type == "REG"]
dates = G.groupby(["season", "week"]).gameday.agg(lambda s: s.mode().iloc[0])
ssr = []
for (y, w), dt in dates.items():
    if y < 2024: continue
    fs = glob.glob(SS + f"*_dk_*.csv.gz")
    # main slate: date = Sunday of that week; pick the main file on/near that date
    sun = pd.Timestamp(dt)
    for off in range(0, 7):
        ds = (sun + pd.Timedelta(days=off)).strftime("%Y-%m-%d")
        cand = [f for f in fs if f.split("/")[-1].startswith(ds) and "Main" in f]
        if cand: break
    if not cand: continue
    s = pd.read_csv(cand[0]); s["season"] = y; s["week"] = w; s["key"] = s.name.astype(str).map(norm_name); s["team"] = s.team.map(fix)
    ssr.append(s[["season", "week", "key", "team", "salary", "proj", "proj_std", "p85", "p95", "proj_own_mme", "actual_own_milly"]])
SSD = pd.concat(ssr).drop_duplicates(["season", "week", "key"])
SSD = SSD.rename(columns={"team": "ss_team"})
M = M.merge(SSD, on=["season", "week", "key"], how="left")
print("with SS proj", M.groupby("season").proj.apply(lambda s: s.notna().mean()).round(3).to_dict())
M.to_pickle("/home/user/work/pw.pkl")
print(M.shape)
