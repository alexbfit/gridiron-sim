"""Q542: Showdown CPT / FLEX ownership model. 2024 real Showdown boards (largest per game, SaberSim archive with player_exposures),
SaberSim projections as the input (live would feed ours). Per game and slot: softmax of a*z(proj) + b*z(value) + position terms,
x 100 (CPT, one slot) or x 500 (FLEX, five slots), FLEX capped at 100. Fit on games before 2024-11-01, hold out the rest.
Reference: SaberSim's pre-lock proj_own (one number per player, compared to CPT+FLEX total)."""
import os, json, gzip, glob, numpy as np, pandas as pd
from scipy.optimize import minimize
SS = "/home/user/gridiron-sim/backtests/fields/sabersim/nfl"
c = pd.read_csv("/home/user/lb/contests_index.csv"); s = c[(c.game_type == "Showdown Captain Mode")].copy()
s = s[s.contest_id.map(lambda x: os.path.exists(f"/home/user/lb/leaderboards/nfl/contest_{x}.json.gz"))].sort_values("entries").groupby("slate_id").tail(1)
POSF = {}
for f in glob.glob(f"{SS}/players/*Main*.csv.gz"):
    p = pd.read_csv(f, usecols=["name", "pos"]); POSF.update({n: str(q).split("/")[0] for n, q in zip(p.name, p.pos) if q == q})
R = pd.read_csv("/home/user/nflv/roster_2024.csv")  # nflverse 2024 rosters: labels kickers (Main files have no K) and fills gaps
for n, q in zip(R.full_name, R.position):
    if q == "K" or n not in POSF: POSF[n] = {"FB": "RB"}.get(q, q)
rows = []
for r in s.itertuples():
    f = f"{SS}/players/{os.path.basename(r.slate_dir)}.csv.gz"
    if not os.path.exists(f): continue
    p = pd.read_csv(f); z = json.load(gzip.open(f"/home/user/lb/leaderboards/nfl/contest_{r.contest_id}.json.gz")); ex = z.get("player_exposures") or {}
    if not ex: continue
    g = p.sort_values("salary").groupby("pid").agg(name=("name", "first"), team=("team", "first"), sal=("salary", "min"), proj=("proj", "first"), ssown=("proj_own_mme", "first")).reset_index()
    g = g[g.proj > 0]
    g["pos"] = [POSF.get(n, "DST" if len(n.split()) == 1 or "DST" in n else "UNK") for n in g.name]
    g["cpt"] = [100 * ex.get(f"{i}CPT|All", 0.0) for i in g.pid]; g["flex"] = [100 * ex.get(f"{i}|All", 0.0) for i in g.pid]
    g["date"] = r.date; g["gid"] = r.slate_id; g["n"] = r.entries; rows.append(g)
D = pd.concat(rows, ignore_index=True); D["value"] = D.proj / (D.sal / 1000)
print(f"games {D.gid.nunique()}, players {len(D)}, CPT own sums ~{D.groupby('gid').cpt.sum().mean():.0f}, FLEX ~{D.groupby('gid').flex.sum().mean():.0f}; pos unknown {(D.pos == 'UNK').mean():.2f}")
z = lambda a: (a - a.mean()) / (a.std() or 1)
POS = ["QB", "RB", "WR", "TE", "K", "DST"]
def pred(g, w, tot, cap):
    e = np.exp(w[0] * z(g.proj) + w[1] * z(g.value) + sum(w[2 + k] * (g.pos == q) for k, q in enumerate(POS[1:])))
    return np.minimum(cap, tot * e / e.sum())
def fit(T, col, tot, cap):
    G = [g for _, g in T.groupby("gid")]
    loss = lambda w: -sum((g[col] / max(g[col].sum(), 1e-9) * np.log(np.maximum(pred(g, w, tot, cap) / tot, 1e-12))).sum() for g in G)
    return minimize(loss, np.r_[1.0, 0.3, np.zeros(len(POS) - 1)], method="Powell").x
D.loc[~D.pos.isin(["QB", "RB", "WR", "TE", "K", "DST"]), "pos"] = "UNK"
print(D.pos.value_counts().to_dict())
gids = sorted(D.gid.unique(), key=lambda g: D[D.gid == g].date.iloc[0]); folds = {g: k % 5 for k, g in enumerate(gids)}; D["fold"] = D.gid.map(folds)
P = {"cpt": pd.Series(np.nan, index=D.index), "flex": pd.Series(np.nan, index=D.index)}
for k in range(5):
    tr, te = D[D.fold != k], D[D.fold == k]
    for col, tot, cap in (("cpt", 100.0, 100.0), ("flex", 500.0, 100.0)):
        w = fit(tr, col, tot, cap); P[col].loc[te.index] = pd.concat([pred(g, w, tot, cap) for _, g in te.groupby("gid")]).reindex(te.index)
for col in ("cpt", "flex"):
    print(f"{col:4s} 5-fold CV ({D.gid.nunique()} games): mae {np.abs(P[col] - D[col]).mean():.2f} corr {np.corrcoef(P[col], D[col])[0, 1]:.3f}")
tm = P["cpt"] + P["flex"]; ta = D.cpt + D.flex
print(f"total CV: model mae {np.abs(tm - ta).mean():.2f} corr {np.corrcoef(tm, ta)[0, 1]:.3f} | SaberSim proj_own mae {np.abs(D.ssown - ta).mean():.2f} corr {np.corrcoef(D.ssown, ta)[0, 1]:.3f}")
out = {}
for col, tot, cap in (("cpt", 100.0, 100.0), ("flex", 500.0, 100.0)): out[col] = [round(float(x), 3) for x in fit(D, col, tot, cap)]
print("final w", out)
json.dump(dict(form="per game softmax of w0 z(proj) + w1 z(value) + pos terms (RB,WR,TE,K,DST vs QB); CPT x100, FLEX x500 cap 100; kickers labelled from nflverse rosters; fit on 38 real 2024 Showdown boards with SaberSim proj (roadmap Q542)", pos=POS, w=out), open("/home/user/q542/q542_coef.json", "w"), indent=1)
