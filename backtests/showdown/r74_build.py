"""Round 74 build: props-based synthetic Showdown set for 2024 and 2025 (queue Q02 without SaberSim).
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
SEASON, ST = int(sys.argv[1]), sys.argv[2]; D = os.path.join(paths.REPO, "data", "props_hist")
f = {2024: ["props_2024_7am_full.csv.gz"], 2025: ["props_2025_7am_core.csv.gz"]}[SEASON]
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
CV = {"QB": .45, "RB": .6, "WR": .7, "TE": .75}; rng = np.random.default_rng(74); S = 2000; out = {}
idx = sorted(set(over.index.droplevel(["k"])) | set(td.index.droplevel(["k"])))
for (wk, gid) in idx:
    ks = set(over.loc[(wk, gid)].index) if (wk, gid) in over.index.droplevel("k") else set()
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
        if mu >= 4: pl.append(dict(name=r.player_display_name, pos=pos, team=r.team, proj=float(mu), act=float(r.dk)))
    pl = sorted(pl, key=lambda p: -p["proj"])[:16]
    if len({p["team"] for p in pl}) < 2 or len(pl) < 10: continue
    n = len(pl); team = [p["team"] for p in pl]; teams = sorted(set(team))
    G = rng.standard_normal(S); TP = {t: rng.standard_normal(S) for t in teams}; TR = {t: rng.standard_normal(S) for t in teams}
    X = np.zeros((S, n), np.float32)
    for j, p in enumerate(pl):
        if p["pos"] == "RB": z = np.sqrt(.05) * G + np.sqrt(.05) * TR[p["team"]]; rest = 1 - .10
        else: z = np.sqrt(.05) * G + np.sqrt(.25) * TP[p["team"]]; rest = 1 - .30
        z = z + np.sqrt(rest) * rng.standard_normal(S); cv = CV[p["pos"]]; m = 1.08 * p["proj"]; k_ = 1 / cv ** 2
        X[:, j] = stats.gamma.ppf(stats.norm.cdf(z), k_, scale=m / k_)
    out[f"{SEASON}_{wk:02d}_{gid[:8]}"] = dict(pl=pl, X=X)
pickle.dump(out, open(os.path.join(paths.cache("showdown"), f"props_synth_{SEASON}.pkl"), "wb"))
print(SEASON, "games", len(out), "players/game", np.mean([len(v["pl"]) for v in out.values()]).round(1))
