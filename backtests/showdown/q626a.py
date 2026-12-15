"""Q626 part 1: how often do 2-kicker Showdown lineups land in the real top 1% vs their field share, by closing game total?
Boards: the 92 real 2024 Showdown contests (sdload, SaberSim lb archive) + the 2026 TNF 12/10 (198629236) and MNF 12/14 (198706634,
198706651) DK standings. Kickers: nflverse position K by (name, team) for 2024; hand-listed for the 2026 boards.
Totals: nflverse games.csv (closing total_line). argv: games.csv path. Output: per-board rows /home/user/q626a_rows.pkl + summary."""
import os, sys, re, csv, pickle, collections
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "sabersim"))
import numpy as np, pandas as pd
import sdload
GM = pd.read_csv(sys.argv[1]); GM = GM[GM.season.isin([2024, 2026])]
NV = pd.read_csv("/home/user/nfv/stats_player_week_2024.csv.gz", low_memory=False)
FIX = {"LA": "LAR"}
KN = {(sdload.norm(r.player_display_name), FIX.get(r.team, r.team)) for r in NV[NV.position == "K"].itertuples()}
rows = []


def summarize(tag, date, teams, lus_k, pts, NF):
    pts = np.asarray(pts, float); k = np.asarray(lus_k); t1 = np.sort(pts)[::-1][max(0, int(np.ceil(.01 * NF)) - 1)]
    top = pts >= t1
    LON = {"2024-10-13": ["CHI", "JAX"], "2024-10-20": ["JAX", "NE"]}
    if "vs" in teams: teams = LON[date]
    teams = ["LA" if t == "LAR" else t for t in teams]
    g = GM[(GM.home_team.isin(teams)) & (GM.away_team.isin(teams))].copy()
    g = g[(pd.to_datetime(g.gameday) - pd.Timestamp(date)).abs() <= pd.Timedelta(days=2)]
    tot = float(g.total_line.iloc[0]) if len(g) else np.nan; real = float(g.away_score.iloc[0] + g.home_score.iloc[0]) if len(g) else np.nan
    rows.append(dict(tag=tag, date=date, teams="-".join(sorted(teams)), NF=NF, total=tot, real=real, f2k=float((k == 2).mean()), t2k=float((k[top] == 2).mean()),
                     n_top=int(top.sum()), n_top2k=int((k[top] == 2).sum()), f1k=float((k == 1).mean()), t1k=float((k[top] == 1).mean()),
                     f0k=float((k == 0).mean()), t0k=float((k[top] == 0).mean()), win2k=int(k[np.argmax(pts)] == 2)))


for z in sdload.load():
    ss = z["ss"]; teams = [FIX.get(t, t) for t in z["teams"]]
    isk = np.array([(sdload.norm(r["name"]), FIX.get(r["team"], r["team"])) in KN for r in ss])
    lu = np.asarray(z["lu"]); kk = isk[lu].sum(1)
    if isk.sum() == 0: print("no K found", z["cid"], teams); continue
    summarize(z["cid"], z["date"], teams, kk, z["pts"], z["NF"])
K26 = {"198629236": ("2026-12-10", ["MIN", "NE"], {"Andy Borregales", "Will Reichard"}),
       "198706634": ("2026-12-14", ["PIT", "JAX"], {"Cam Little", "Chris Boswell"}),
       "198706651": ("2026-12-14", ["PIT", "JAX"], {"Cam Little", "Chris Boswell"})}
for cid, (date, teams, ks) in K26.items():
    d = pd.read_csv(f"/home/user/mnf/contest-standings-{cid}.csv", usecols=["Rank", "Points", "Lineup"], low_memory=False).dropna(subset=["Lineup"])
    pl = [re.split(r" (?:CPT|FLEX) ", " " + s)[1:] for s in d.Lineup]
    kk = [sum(p.strip() in ks for p in x) for x in pl]
    summarize(cid, date, teams, kk, d.Points.values, len(d))
D = pd.DataFrame(rows); pickle.dump(D, open("/home/user/q626a_rows.pkl", "wb"))
D["bucket"] = pd.cut(D.total, [0, 42.01, 46.01, 99], labels=["<=42", "42.5-46", ">46"])
print(D[["tag", "date", "teams", "NF", "total", "real", "f2k", "t2k", "n_top", "n_top2k", "win2k"]].tail(6).to_string())
print("boards", len(D), "missing total", D.total.isna().sum())
for b, d in D.groupby("bucket", observed=True):
    w = d.n_top; print(f"total {b:8} boards {len(d):3} field 2K {d.f2k.mean():.3f} top1% 2K {(d.n_top2k.sum() / w.sum()):.3f} ratio {(d.n_top2k.sum() / w.sum()) / d.f2k.mean():.2f}"
                       f" | 0K field {d.f0k.mean():.3f} top {np.average(d.t0k, weights=w):.3f} | 1K field {d.f1k.mean():.3f} top {np.average(d.t1k, weights=w):.3f} | 2K winners {d.win2k.sum()}/{len(d)}")
print("per-board means (each board weighs 1), 2024 only then all:")
for nm, d in (("2024", D[D.date < "2025"]), ("all", D)):
    for b, e in d.groupby("bucket", observed=True):
        dd = e.t2k - e.f2k; print(f"  {nm:4} {b:8} n {len(e):3} field {e.f2k.mean():.3f} top1% {e.t2k.mean():.3f} diff {dd.mean():+.3f} se {dd.std() / len(e) ** .5:.3f} over-index {(dd > 0).sum()}/{len(e)}")
d = D[D.tag.str.len() > 0]; w = d.n_top
print(f"ALL boards {len(d)} field 2K {d.f2k.mean():.3f} top1% 2K {d.n_top2k.sum() / w.sum():.3f}; boards where 2K over-index in top1%: {(d.t2k > d.f2k).sum()}/{len(d)}")
D["low_real"] = D.real < D.total
for b, d in D.groupby("low_real"):
    w = d.n_top; print(f"real total {'UNDER' if b else 'OVER '} close: boards {len(d)} field 2K {d.f2k.mean():.3f} top1% 2K {d.n_top2k.sum() / w.sum():.3f} 2K winners {d.win2k.sum()}")
