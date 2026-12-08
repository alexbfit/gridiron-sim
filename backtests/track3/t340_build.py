"""T3-40 build (T3h): as T3-30 but each player's cv is scaled by his own alt-line ladder spread (books' ceiling view):
yards ladder (QB pass, RB rush, WR/TE receiving *_alternate), P(over) from price x 0.93, y50 / y10 interpolated in log-odds,
spread = (y10 - y50) / y50, multiplier = spread / the position median that season, clipped 0.6-1.6 (1 when no ladder).
-> cache/weekly/synthv_<season>.pkl
T3-30 doc: (queue Q47): classic synthetic main slates for 2024 and 2025 from 7am props + nflverse actuals.
Per week: every main-slate game in data/props_hist; players with props (QB/RB/WR/TE), projection from consensus lines as
in showdown/r74c_build.py (QB 0.04 pass yds + 4 pass TD line - 0.8 + 0.1 rush yds + 6 P(TD); others 0.1 (rush+rec yds) +
receptions + 6 P(TD)); top 3 QB... kept by projection (>= 3, at most 2 QB / 4 RB / 6 WR / 3 TE per team).
No DST (props carry none): 8-man lineup QB, 2-3 RB, 3-4 WR, 1 TE, salary cap 46,600 (50K minus an average DST).
Salaries: each position's projection rank gets the salary at that rank in the real 2026 week-8 DK pool.
Sim: gamma marginals (mean 1.08 x proj, cv QB .45 RB .6 WR .7 TE .75) on a Gaussian copula with the R76 real role
correlations within each game, 0 across games, 2,000 draws. Actual = DK points from nflverse weekly stats.
-> cache/weekly/synth_<season>.pkl {week: dict(P=..., M=...)} in the pool format (players dict, matrix dict)."""
import os, sys, re, pickle, unicodedata
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
import numpy as np, pandas as pd
from scipy import stats
SEASON = int(sys.argv[1]); D = os.path.join(paths.REPO, "data", "props_hist")
f = {2024: ["props_2024_7am_full.csv.gz"], 2025: ["props_2025_7am_core.csv.gz", "props_2025_7am_extra.csv.gz"]}[SEASON]
pr = pd.concat([pd.read_csv(os.path.join(D, x)) for x in f]); pr = pr[pr.bookmaker.notna()]
norm = lambda s: re.sub(r"[^a-z]", "", re.sub(r"\b(jr|sr|ii|iii|iv)\b", "", unicodedata.normalize("NFKD", str(s)).lower()))
pr["k"] = pr.player.map(norm)
over = pr[(pr.label == "Over") & pr.point.notna() & ~pr.market.str.endswith("_alternate")].groupby(["week", "game_id", "k", "market"]).point.median().unstack()
def prob(a): a = float(a); return 100 / (a + 100) if a > 0 else -a / (-a + 100)
td = pr[(pr.market == "player_anytime_td") & (pr.label == "Yes")].copy(); td["p"] = td.price.map(prob) * .92
td = td.groupby(["week", "game_id", "k"]).p.median()
st = pd.read_csv(os.path.join(paths.CACHE, f"ps{SEASON}w.csv"), low_memory=False); st = st[st.season_type == "REG"].copy(); st["k"] = st.player_display_name.map(norm)
z = lambda c: st[c].fillna(0) if c in st else 0
st["dk"] = (.04 * z("passing_yards") + 4 * z("passing_tds") - z("passing_interceptions") + .1 * z("rushing_yards") + 6 * z("rushing_tds") + z("receptions")
            + .1 * z("receiving_yards") + 6 * z("receiving_tds") - z("rushing_fumbles_lost") - z("receiving_fumbles_lost") - z("sack_fumbles_lost")
            + 2 * (z("passing_2pt_conversions") + z("rushing_2pt_conversions") + z("receiving_2pt_conversions")) + 6 * z("special_teams_tds")
            + 3 * (z("passing_yards") >= 300) + 3 * (z("rushing_yards") >= 100) + 3 * (z("receiving_yards") >= 100))
stx = st.set_index(["week", "k"])
LMK = {"QB": "player_pass_yds_alternate", "RB": "player_rush_yds_alternate", "WR": "player_reception_yds_alternate", "TE": "player_reception_yds_alternate"}
alt = pr[pr.market.str.endswith("_alternate") & (pr.label == "Over") & pr.point.notna()].copy(); alt["p"] = alt.price.map(prob) * .93
def ladder_spread(wk, gid, k, mk):
    a = alt[(alt.week == wk) & (alt.game_id == gid) & (alt.k == k) & (alt.market == mk)]
    if len(a) < 4: return None
    g = a.groupby("point").p.median().sort_index(); x = g.index.values.astype(float); lo = np.log(np.clip(g.values, .01, .99) / (1 - np.clip(g.values, .01, .99)))
    if lo[0] < 0 or lo[-1] > -1.5: return None
    y50 = np.interp(0.0, lo[::-1], x[::-1]); y10 = np.interp(np.log(.1 / .9), lo[::-1], x[::-1])
    return (y10 - y50) / max(y50, 5)
b8 = pickle.load(open(os.path.join(paths.cache("weekly"), "pool_8_7.pkl"), "rb"))["players"]
LAD = {p: sorted([float(v["salary"]) for v in b8.values() if v["pos"] == p], reverse=True) for p in ("QB", "RB", "WR", "TE")}
CV = {"QB": .45, "RB": .6, "WR": .7, "TE": .75}; CAPS = {"QB": 2, "RB": 4, "WR": 6, "TE": 3}; rng = np.random.default_rng(SEASON); S = 2000; out = {}
def cor(a, b, rka, rkb):
    pa, pb = sorted([a["pos"], b["pos"]])
    if a["team"] == b["team"]:
        if {a["pos"], b["pos"]} == {"QB", "WR"}: return .39 if (rkb if b["pos"] == "WR" else rka) == 0 else .34
        return {("QB", "TE"): .27, ("QB", "RB"): .06, ("RB", "WR"): .03, ("WR", "WR"): .02, ("TE", "WR"): .02, ("RB", "TE"): .03, ("RB", "RB"): 0.0, ("TE", "TE"): 0.0}.get((pa, pb), .03)
    if pa == pb == "QB": return .15
    if "QB" in (pa, pb) and ({pa, pb} & {"WR", "TE"}): return .09
    if (pa, pb) == ("RB", "WR"): return .05
    if pa == pb == "RB": return -.13
    return .03
MED = {"QB": .451, "RB": 1.238, "WR": 1.38, "TE": 1.38}   # 2024 ladder medians (pre-pass)
WEEKS_ = sorted(set(over.index.get_level_values("week")))
for wk in WEEKS_:
    P, M = {}, {}
    for gid in sorted(set(over.loc[wk].index.get_level_values("game_id"))):
        ks = set(over.loc[(wk, gid)].index)
        try: ks |= set(td.loc[(wk, gid)].index)
        except KeyError: pass
        pl = []
        for k in ks:
            if (wk, k) not in stx.index: continue
            r = stx.loc[(wk, k)]; r = r.iloc[0] if isinstance(r, pd.DataFrame) else r
            pos = r.position
            if pos not in CV: continue
            g = lambda m: over.loc[(wk, gid, k), m] if (wk, gid, k) in over.index and m in over.columns and pd.notna(over.loc[(wk, gid, k), m]) else 0.0
            ptd = float(td.get((wk, gid, k), 0.0))
            mu = (0.04 * g("player_pass_yds") + 4 * g("player_pass_tds") - .8 + .1 * g("player_rush_yds") + 6 * ptd) if pos == "QB" else (.1 * (g("player_rush_yds") + g("player_reception_yds")) + g("player_receptions") + 6 * ptd)
            if mu >= 3: pl.append(dict(name=r.player_display_name, pos=pos, team=r.team, opp=r.opponent_team, proj=float(mu), act=float(r.dk), spread=ladder_spread(wk, gid, k, LMK[pos])))
        pl.sort(key=lambda p: -p["proj"]); keep, cnt = [], {}
        for p in pl:
            c = (p["team"], p["pos"])
            if cnt.get(c, 0) < CAPS[p["pos"]]: keep.append(p); cnt[c] = cnt.get(c, 0) + 1
        pl = keep
        if len({p["team"] for p in pl}) < 2 or sum(p["pos"] == "QB" for p in pl) < 2: continue
        n = len(pl); rk = [sum(1 for q in pl[:j] if q["team"] == p["team"] and q["pos"] == p["pos"]) for j, p in enumerate(pl)]
        R = np.eye(n)
        for i in range(n):
            for j in range(i + 1, n): R[i, j] = R[j, i] = cor(pl[i], pl[j], rk[i], rk[j])
        w, V = np.linalg.eigh(R); R = V @ np.diag(np.clip(w, 1e-3, None)) @ V.T; d = np.sqrt(np.diag(R)); R = R / d[:, None] / d[None, :]
        Z = rng.standard_normal((S, n)) @ np.linalg.cholesky(R).T
        for j, p in enumerate(pl):
            cv = CV[p["pos"]] * (np.clip(p["spread"] / MED[p["pos"]], .6, 1.6) if p.get("spread") is not None and MED.get(p["pos"]) else 1.0); m = 1.08 * p["proj"]; k_ = 1 / cv ** 2
            pid = f"{SEASON}{wk:02d}{gid[:6]}{j:02d}"; P[pid] = dict(p, game=gid[:8], status="", own=1.0)
            M[pid] = stats.gamma.ppf(stats.norm.cdf(Z[:, j]), k_, scale=m / k_).astype(np.float32)
    for p in ("QB", "RB", "WR", "TE"):
        ids = sorted([i for i in P if P[i]["pos"] == p], key=lambda i: -P[i]["proj"])
        for r, i in enumerate(ids): P[i]["salary"] = LAD[p][min(r, len(LAD[p]) - 1)]
    if len({P[i]["game"] for i in P}) >= 8: out[wk] = dict(P=P, M=M)
    print(SEASON, wk, len({P[i]["game"] for i in P}), "games", len(P), "players", flush=True)
pickle.dump(out, open(os.path.join(paths.cache("weekly"), f"synthv_{SEASON}.pkl"), "wb"))
