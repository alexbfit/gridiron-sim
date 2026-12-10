"""Night variant (Q481, r82n_build.py): same build on data/props_hist/props_<yr>_night_core.csv.gz (TNF/SNF/MNF, kickoff-2h snapshots); totals/spreads come from nflverse games.csv closing lines (not in the night pull). Writes props_synthk2_night_<yr>.pkl.
Was: Round 82c build (Q351): R82b plus late scratches kept at 0 actual (old build dropped propped players with no stats row). SUF=_sc.
Round 82b build: R80 with K/DST calibrated by R82 (K proj x1.28, DST proj x1.5; K-own DST .23, K-own QB .06, K-own RB .10, K-opp RB -.10, DST-opp QB -.46, DST-opp skill -.28, DST-own RB .04).
Was Round 80 build (queue Q45): R74c plus a kicker and a DST per team and top 20 players (proj >= 2). K proj = 0.30 x implied team points; DST proj = 8.5 - 0.20 x opponent implied points (implied from the consensus total and spread). Actuals: K from nflverse player kicking (PAT 1, FG <40 3, 40-49 4, 50+ 5); DST from nflverse team stats (sacks, INT 2, fumble rec 2, def/ST TDs 6, safeties 2, blocks 2) + DK points-allowed tiers, opponent points rebuilt from its TDs/FGs/PATs. Copula: K-own QB .25, K-own pass catchers .10, DST-opp QB -.35, DST-opp skill -.15, DST-own RB .10, K-opp K .05, else .03 within game. K cv .55, DST cv .9 (normal, floor -4).
Was Round 74c build: same as R74 but the copula uses the REAL 2024-25 role correlations from R76 (QB-WR1 .39, QB-WR2+ .34, QB-TE .27, QB-RB .06, RB-WR .03, WR-WR .02, WR-TE .02, RB-TE .03, RB-RB .00, QB-oppQB .15, QB-opp pass catcher .09, RB-oppWR .05, RB-oppRB -.13, other cross-team .03), nearest-PD + Cholesky.
Was Round 74 build: props-based synthetic Showdown set for 2024 and 2025 (queue Q02 without SaberSim).
Per game: players with 7am props (data/props_hist), projection from consensus lines (median across books):
QB 0.04 pass yds + 4 pass TD line - 0.8 + 0.1 rush yds + 6 P(TD); RB/WR/TE 0.1 (rush + rec yds) + receptions + 6 P(TD),
P(TD) = devigged anytime-TD price. Sim: gamma marginals (mean 1.08 x projection; cv QB .45 RB .6 WR .7 TE .75) on a
Gaussian copula with a game factor (0.05), a team pass factor for QB/WR/TE (0.25) and a team factor for RBs (0.05).
2,000 draws. Actual DK points from nflverse (PPR + 3-point yardage bonuses). Top 16 by projection, projection >= 4.
argv: season nflverse_csv_gz -> cache/showdown/props_synth_<season>.pkl"""
import os, sys, re, pickle, unicodedata, collections
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
import numpy as np, pandas as pd
from scipy import stats
SEASON, ST, TS = int(sys.argv[1]), sys.argv[2], sys.argv[3]; D = os.path.join(paths.REPO, "data", "props_hist")
f = [f"props_{SEASON}_night_core.csv.gz"]
pr = pd.concat([pd.read_csv(os.path.join(D, x)) for x in f]); pr = pr[pr.bookmaker.notna()]
norm = lambda s: re.sub(r"[^a-z]", "", re.sub(r"\b(jr|sr|ii|iii|iv)\b", "", unicodedata.normalize("NFKD", str(s)).lower()))
pr["k"] = pr.player.map(norm)
over = pr[(pr.label == "Over") & pr.point.notna() & ~pr.market.str.endswith("_alternate")].groupby(["week", "game_id", "k", "market"]).point.median().unstack()
def prob(a): a = float(a); return 100 / (a + 100) if a > 0 else -a / (-a + 100)
td = pr[(pr.market == "player_anytime_td") & (pr.label == "Yes")].copy(); td["p"] = td.price.map(prob) * .92
td = td.groupby(["week", "game_id", "k"]).p.median()
st = pd.read_csv(ST, low_memory=False); st = st[st.season_type == "REG"].copy(); st["k"] = st.player_display_name.map(norm)
st["dk"] = st.fantasy_points_ppr + 3 * (st.passing_yards >= 300) + 3 * (st.rushing_yards >= 100) + 3 * (st.receiving_yards >= 100)
stx = st.set_index(["week", "k"])
NAME = {"Arizona Cardinals": "ARI", "Atlanta Falcons": "ATL", "Baltimore Ravens": "BAL", "Buffalo Bills": "BUF", "Carolina Panthers": "CAR", "Chicago Bears": "CHI", "Cincinnati Bengals": "CIN", "Cleveland Browns": "CLE", "Dallas Cowboys": "DAL", "Denver Broncos": "DEN", "Detroit Lions": "DET", "Green Bay Packers": "GB", "Houston Texans": "HOU", "Indianapolis Colts": "IND", "Jacksonville Jaguars": "JAX", "Kansas City Chiefs": "KC", "Las Vegas Raiders": "LV", "Los Angeles Chargers": "LAC", "Los Angeles Rams": "LA", "Miami Dolphins": "MIA", "Minnesota Vikings": "MIN", "New England Patriots": "NE", "New Orleans Saints": "NO", "New York Giants": "NYG", "New York Jets": "NYJ", "Philadelphia Eagles": "PHI", "Pittsburgh Steelers": "PIT", "San Francisco 49ers": "SF", "Seattle Seahawks": "SEA", "Tampa Bay Buccaneers": "TB", "Tennessee Titans": "TEN", "Washington Commanders": "WAS"}
_gm = pd.read_csv(os.environ.get("GAMES", "/tmp/games.csv")); _gm = _gm[(_gm.season == SEASON) & (_gm.game_type == "REG")]
_ab = {v: k for k, v in {"Arizona Cardinals": "ARI", "Atlanta Falcons": "ATL", "Baltimore Ravens": "BAL", "Buffalo Bills": "BUF", "Carolina Panthers": "CAR", "Chicago Bears": "CHI", "Cincinnati Bengals": "CIN", "Cleveland Browns": "CLE", "Dallas Cowboys": "DAL", "Denver Broncos": "DEN", "Detroit Lions": "DET", "Green Bay Packers": "GB", "Houston Texans": "HOU", "Indianapolis Colts": "IND", "Jacksonville Jaguars": "JAX", "Kansas City Chiefs": "KC", "Las Vegas Raiders": "LV", "Los Angeles Chargers": "LAC", "Los Angeles Rams": "LA", "Miami Dolphins": "MIA", "Minnesota Vikings": "MIN", "New England Patriots": "NE", "New Orleans Saints": "NO", "New York Giants": "NYG", "New York Jets": "NYJ", "Philadelphia Eagles": "PHI", "Pittsburgh Steelers": "PIT", "San Francisco 49ers": "SF", "Seattle Seahawks": "SEA", "Tampa Bay Buccaneers": "TB", "Tennessee Titans": "TEN", "Washington Commanders": "WAS"}.items()}
_gid = pr.drop_duplicates(["week", "game_id"])[["week", "game_id", "home_team", "away_team"]]
_t, _s = {}, {}
for _r in _gid.itertuples():
    _m = _gm[(_gm.week == _r.week) & (_gm.home_team.map(_ab) == _r.home_team) & (_gm.away_team.map(_ab) == _r.away_team)]
    if len(_m) != 1: continue
    _m = _m.iloc[0]; _t[(_r.week, _r.game_id)] = float(_m.total_line)
    _s[(_r.week, _r.game_id, _r.home_team)] = -float(_m.spread_line); _s[(_r.week, _r.game_id, _r.away_team)] = float(_m.spread_line)
tot = pd.Series(_t); tot.index = pd.MultiIndex.from_tuples(tot.index, names=["week", "game_id"])
spr = pd.Series(_s); spr.index = pd.MultiIndex.from_tuples(spr.index, names=["week", "game_id", "label"])
tm = pd.read_csv(TS, low_memory=False); tm = tm[tm.season_type == "REG"].copy()
g0 = lambda c: tm[c].fillna(0) if c in tm.columns else 0
tm["pts"] = 6 * (g0("passing_tds") + g0("rushing_tds") + g0("special_teams_tds") + g0("def_tds") + g0("fumble_recovery_tds")) + 3 * g0("fg_made") + g0("pat_made") + 2 * (g0("passing_2pt_conversions") + g0("rushing_2pt_conversions"))
tmx = tm.set_index(["week", "team"])
def pa_pts(p): return 10 if p == 0 else 7 if p <= 6 else 4 if p <= 13 else 1 if p <= 20 else 0 if p <= 27 else -1 if p <= 34 else -4
kk = st[st.position == "K"].copy(); kk["kdk"] = g0("pat_made").loc[kk.index] if False else 0
kpts = lambda r: (r.get("pat_made", 0) or 0) + 3 * ((r.get("fg_made_0_19", 0) or 0) + (r.get("fg_made_20_29", 0) or 0) + (r.get("fg_made_30_39", 0) or 0)) + 4 * (r.get("fg_made_40_49", 0) or 0) + 5 * ((r.get("fg_made_50_59", 0) or 0) + (r.get("fg_made_60_", 0) or 0))
CV = {"QB": .45, "RB": .6, "WR": .7, "TE": .75, "K": .55, "DST": .9}; rng = np.random.default_rng(74); S = int(os.environ.get("S", 2000)); out = {}
idx = sorted(set(over.index.droplevel(["k"])) | set(td.index.droplevel(["k"])))
KHIST = {}
for _, _r in st.iterrows(): KHIST.setdefault(_r.k, []).append((int(_r.week), _r))
for (wk, gid) in idx:
    ks = set(over.loc[(wk, gid)].index) if (wk, gid) in over.index.droplevel("k") else set()
    try: ks |= set(td.loc[(wk, gid)].index)
    except KeyError: pass
    pl = []
    for k in ks:
        if (wk, k) not in stx.index:
            # Q351 leak fix: a player with 7am props but no stats row that week was a late scratch (or a name mismatch). The old build
            # dropped him, which hides the zeros a real pre-lock pool carries. Keep him at 0 actual, team/pos from his nearest week.
            hist = KHIST.get(k)
            if not hist: continue
            w_, r = min(hist, key=lambda t: (abs(t[0] - wk), t[0] > wk)); r = r.copy(); r["dk"] = 0.0
        else:
            r = stx.loc[(wk, k)]; r = r.iloc[0] if isinstance(r, pd.DataFrame) else r
        pos = r.position
        if pos not in CV: continue
        g = lambda m: over.loc[(wk, gid, k), m] if (wk, gid, k) in over.index and m in over.columns and pd.notna(over.loc[(wk, gid, k), m]) else 0.0
        ptd = float(td.get((wk, gid, k), 0.0))
        mu = (0.04 * g("player_pass_yds") + 4 * g("player_pass_tds") - .8 + .1 * g("player_rush_yds") + 6 * ptd) if pos == "QB" else (.1 * (g("player_rush_yds") + g("player_reception_yds")) + g("player_receptions") + 6 * ptd)
        if mu >= 2: pl.append(dict(name=r.player_display_name, pos=pos, team=r.team, proj=float(mu), act=float(r.dk)))
    pl = [p for p in pl if p["proj"] >= 2]
    tc = collections.Counter(p["team"] for p in pl if p["act"] != 0.0 or True)
    teams2 = sorted(t for t, _ in tc.most_common(2))
    pl = [p for p in pl if p["team"] in teams2]   # a traded/scratched player's nearest-week team may not be in this game
    if len(teams2) != 2 or (wk, gid) not in tot.index: continue
    T_ = float(tot.loc[(wk, gid)]); imp = {}
    try:
        for full, ab in NAME.items():
            if ab in teams2 and (wk, gid, full) in spr.index: imp[ab] = T_ / 2 - float(spr.loc[(wk, gid, full)]) / 2
    except Exception: pass
    if len(imp) != 2: continue
    extra = []
    for t in teams2:
        o = [u for u in teams2 if u != t][0]
        kr = st[(st.week == wk) & (st.team == t) & (st.position == "K")]
        if len(kr): r = kr.iloc[0]; extra.append(dict(name=r.player_display_name, pos="K", team=t, proj=.384 * imp[t], act=float(kpts(r))))
        if (wk, t) in tmx.index and (wk, o) in tmx.index:
            r = tmx.loc[(wk, t)]; r = r.iloc[0] if isinstance(r, pd.DataFrame) else r; ro = tmx.loc[(wk, o)]; ro = ro.iloc[0] if isinstance(ro, pd.DataFrame) else ro
            gv = lambda c: float(r[c]) if c in r.index and pd.notna(r[c]) else 0.0
            dk = gv("def_sacks") + 2 * gv("def_interceptions") + 2 * gv("fumble_recovery_opp") + 6 * (gv("def_tds") + gv("special_teams_tds")) + 2 * gv("def_safeties") + 2 * (gv("def_fg_blocks") + gv("def_punt_blocks") + gv("def_pat_blocks")) + pa_pts(float(ro["pts"]))
            extra.append(dict(name=f"{t} DST", pos="DST", team=t, proj=1.5 * max(1.0, 8.5 - .20 * imp[o]), act=float(dk)))
    pl = sorted(pl, key=lambda p: -p["proj"])[:18] + extra
    pl = sorted(pl, key=lambda p: -p["proj"])
    if len(pl) < 12: continue
    n = len(pl); team = [p["team"] for p in pl]; teams = sorted(set(team))
    rk = {}
    for j, p in enumerate(pl): rk[j] = sum(1 for q in pl[:j] if q["team"] == p["team"] and q["pos"] == p["pos"])
    def cor(i, j):
        a, b = pl[i], pl[j]; pa, pb = sorted([a["pos"], b["pos"]])
        if "K" in (pa, pb) or "DST" in (pa, pb):
            o_ = b if a["pos"] in ("K", "DST") else a; s_ = a if o_ is b else b; same = a["team"] == b["team"]
            if {s_["pos"], o_["pos"]} == {"K", "DST"}: return .23 if same else .0
            if s_["pos"] == o_["pos"]: return .0
            if s_["pos"] == "K": return (.06 if o_["pos"] == "QB" else .10 if o_["pos"] == "RB" else .08) if same else (-.10 if o_["pos"] == "RB" else .0)
            return (.04 if o_["pos"] == "RB" else .0) if same else (-.46 if o_["pos"] == "QB" else -.28)
        if a["team"] == b["team"]:
            if {a["pos"], b["pos"]} == {"QB", "WR"}: w = b if b["pos"] == "WR" else a; return .39 if rk[pl.index(w)] == 0 else .34
            return {("QB", "TE"): .27, ("QB", "RB"): .06, ("RB", "WR"): .03, ("WR", "WR"): .02, ("TE", "WR"): .02, ("RB", "TE"): .03, ("RB", "RB"): 0.0, ("TE", "TE"): 0.0}.get((pa, pb), .03)
        if pa == pb == "QB": return .15
        if "QB" in (pa, pb) and ({pa, pb} & {"WR", "TE"}): return .09
        if (pa, pb) == ("RB", "WR"): return .05
        if pa == pb == "RB": return -.13
        return .03
    R = np.eye(n)
    for i in range(n):
        for j in range(i + 1, n): R[i, j] = R[j, i] = cor(i, j)
    w, V = np.linalg.eigh(R); R = V @ np.diag(np.clip(w, 1e-3, None)) @ V.T; d = np.sqrt(np.diag(R)); R = R / d[:, None] / d[None, :]
    Z = rng.standard_normal((S, n)) @ np.linalg.cholesky(R).T
    X = np.zeros((S, n), np.float32)
    for j, p in enumerate(pl):
        cv = CV[p["pos"]]; m = (1.0 if p["pos"] in ("K", "DST") else 1.08) * p["proj"]; k_ = 1 / cv ** 2
        X[:, j] = np.maximum(-4, m + cv * m * Z[:, j]) if p["pos"] == "DST" else stats.gamma.ppf(stats.norm.cdf(Z[:, j]), k_, scale=m / k_)
    out[f"{SEASON}_{wk:02d}_{gid[:8]}"] = dict(pl=pl, X=X)
pickle.dump(out, open(os.path.join(paths.cache("showdown"), f"props_synthk2_night_{SEASON}.pkl"), "wb"))
print(SEASON, "games", len(out), "players/game", np.mean([len(v["pl"]) for v in out.values()]).round(1))
