"""RM34 (Q106): trailing opportunity-based expected fantasy points (ffopportunity ep_weekly, total_fantasy_points_exp, PPR)
as a projection input. Trailing mean over the prior 4 played weeks (min 2) of xFP and of actual FP.
(a) 2026 builder blend: pool players RB/WR/TE/QB proj >= 3, weeks 5-13. Fit act ~ proj [+ xFP4] [+ FP4] on 5-8, test 9-13.
(b) 2024-25 props-DK (RM33 method) as the projection: fit 2024, test 2025.
Reports rmse, corr and the gain in P(top-decile residual) for players with xFP4 >> proj. argv: ffopp dir, nflverse stats dir."""
import os, sys, re, pickle, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
FD, SD = sys.argv[1], sys.argv[2]; C = paths.cache("weekly")
nm = lambda s: re.sub(r"[^a-z]", "", re.sub(r"\b(jr|sr|ii|iii|iv)\b\.?", "", str(s).lower()))
def trail(y):
    d = pd.read_csv(f"{FD}/ffo_{y}.csv", low_memory=False); d = d[d.week <= 18]
    d["k"] = d.full_name.map(nm); d = d.groupby(["k", "week"]).agg(x=("total_fantasy_points_exp", "sum"), f=("total_fantasy_points", "sum"), pos=("position", "first")).reset_index()
    out = {}
    for k, g in d.groupby("k"):
        g = g.sort_values("week"); W = g.week.values; X = g.x.values; F = g.f.values
        for w in range(2, 19):
            m = (W < w) & (W >= w - 6); idx = np.nonzero(m)[0][-4:]
            if len(idx) >= 2: out[(k, w)] = (X[idx].mean(), F[idx].mean())
    return out
def evaluate(df, lab, tr, te):
    print(f"\n{lab}: n train {tr.sum()} test {te.sum()}")
    y = df.act.values
    for cols in (["proj"], ["proj", "x4"], ["proj", "f4"], ["proj", "x4", "f4"]):
        A = np.c_[np.ones(len(df)), df[cols].values]; c, *_ = np.linalg.lstsq(A[tr], y[tr], rcond=None); e = y[te] - A[te] @ c
        print(f"  act ~ {'+'.join(cols):12s} coefs {np.round(c,3)}  test rmse {np.sqrt((e**2).mean()):.3f}  corr {np.corrcoef(A[te]@c, y[te])[0,1]:.4f}")
    for pos in ("QB", "RB", "WR", "TE"):
        m = (df.pos == pos).values
        if m.sum() < 80: continue
        r = []
        for cols in (["proj"], ["proj", "x4"]):
            A = np.c_[np.ones(len(df)), df[cols].values]; c, *_ = np.linalg.lstsq(A[tr & m], y[tr & m], rcond=None); e = y[te & m] - A[te & m] @ c; r.append(np.sqrt((e ** 2).mean()))
        print(f"    {pos}: rmse proj {r[0]:.3f} -> +x4 {r[1]:.3f}")
    gap = (df.x4 - df.proj).values; res = y - df.proj.values
    for sp, ms in (("train", tr), ("test", te)):
        q = np.quantile(gap[ms], .9); hi = ms & (gap >= q); print(f"  {sp}: xFP4 - proj top decile: resid {res[hi].mean():+.2f} (se {res[hi].std()/np.sqrt(hi.sum()):.2f}) vs rest {res[ms & ~hi].mean():+.2f}")
# (a) 2026
T = trail(2026); rows = []
for W in range(5, 14):
    P = pickle.load(open(f"{C}/pool_{W}_7.pkl", "rb"))["players"]
    for p in P.values():
        if p["pos"] not in ("QB", "RB", "WR", "TE") or not p["proj"] or p["proj"] < 3 or p["act"] is None: continue
        t = T.get((nm(p["name"]), W))
        if t: rows.append((W, p["pos"], p["proj"], t[0], t[1], p["act"]))
D = pd.DataFrame(rows, columns=["week", "pos", "proj", "x4", "f4", "act"])
evaluate(D, "2026 builder blend", (D.week <= 8).values, (D.week >= 9).values)
# (b) 2024-25 props
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
rows = []
for y in (2024, 2025):
    fs = ["props_2024_7am_full.csv.gz"] if y == 2024 else ["props_2025_7am_core.csv.gz"]
    d = pd.concat([pd.read_csv(f"data/props_hist/{f}") for f in fs]); d = d[d.player.notna()]
    L = d[d.label == "Over"].groupby(["week", "player", "market"]).point.median().unstack()
    td = d[(d.market == "player_anytime_td") & (d.label == "Yes")].copy(); td["p"] = np.where(td.price > 0, 100 / (td.price + 100), -td.price / (-td.price + 100)) * .92
    L = L.join(td.groupby(["week", "player"]).p.mean(), how="inner").fillna(0)
    g = lambda c: L[c] if c in L else 0
    L["proj"] = g("player_pass_yds") * .04 + g("player_pass_tds") * 4 + g("player_rush_yds") * .1 + g("player_receptions") + g("player_reception_yds") * .1 + L["p"] * 6
    L = L.reset_index(); L["k"] = L.player.map(nm)
    s = pd.read_csv(f"{SD}/stats_{y}.csv.gz", low_memory=False); s = s[s.season_type == "REG"].copy(); f = lambda c: s[c].fillna(0)
    s["act"] = (f("passing_yards") * .04 + f("passing_tds") * 4 - f("passing_interceptions") + f("rushing_yards") * .1 + f("rushing_tds") * 6 + f("receptions") + f("receiving_yards") * .1 + f("receiving_tds") * 6
                + 3 * (f("passing_yards") >= 300) + 3 * (f("rushing_yards") >= 100) + 3 * (f("receiving_yards") >= 100)); s["k"] = s.player_display_name.map(nm)
    m = L.merge(s[["week", "k", "position", "act"]], on=["week", "k"]); T = trail(y)
    for r in m.itertuples():
        t = T.get((r.k, r.week))
        if t and r.proj >= 3 and r.position in ("QB", "RB", "WR", "TE"): rows.append((y, r.week, r.position, r.proj, t[0], t[1], r.act))
D2 = pd.DataFrame(rows, columns=["season", "week", "pos", "proj", "x4", "f4", "act"])
evaluate(D2, "2024-25 props-DK", (D2.season == 2024).values, (D2.season == 2025).values)
