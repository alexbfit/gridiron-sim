"""T3-32 (queue Q33): which pre-lock signal ranks the slate's top fantasy game best? Real top game = most DK points summed
over the game's players. 2026 weeks 3-12 (sim matrix, actuals): signals sim P(top game), sim mean game total, sim p90 of the
game total, summed projection of the top-16 players. 2024-25 (synthetic slates + props_hist totals market): market total
(median over books), props-implied points (summed projection), synthetic-sim P(top). Report mean rank of the real top game,
top-1 and top-3 hit rate, and log-loss of P(top) where it is a probability."""
import os, sys, pickle, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import *  # noqa
import pandas as pd
def rep(name, R):
    R = np.array(R); print(f"{name:26} weeks {len(R):2} mean rank {R.mean():.2f} top1 {np.mean(R == 1):.2f} top3 {np.mean(R <= 3):.2f}")
res = {k: [] for k in ("2026 sim P(top)", "2026 sim mean total", "2026 sim p90 total", "2026 top-16 proj sum")}; ll = []
for W in (3, 4, 5, 6, 7, 8, 9, 10, 11, 12):
    b, P, M = week(W); games = sorted({P[i]["game"] for i in M})
    G = np.stack([sum(np.asarray(M[i], float) for i in M if P[i]["game"] == g) for g in games]); ptop = np.bincount(G.argmax(0), minlength=len(games)) / G.shape[1]
    real = np.array([sum(P[i]["act"] or 0 for i in P if P[i]["game"] == g) for g in games]); top = int(real.argmax())
    sig = {"2026 sim P(top)": ptop, "2026 sim mean total": G.mean(1), "2026 sim p90 total": np.percentile(G, 90, 1),
           "2026 top-16 proj sum": np.array([sum(sorted([P[i]["proj"] for i in M if P[i]["game"] == g], reverse=True)[:16]) for g in games])}
    for k, v in sig.items(): res[k].append(1 + int((v > v[top]).sum()))
    ll.append(-np.log(max(ptop[top], 1e-3)))
for k, v in res.items(): rep(k, v)
print("2026 sim P(top) log-loss", round(np.mean(ll), 3), "uniform", round(np.mean([np.log(13)] * len(ll)), 3))
D = os.path.join(paths.REPO, "data", "props_hist")
for SEASON, files in ((2024, ["props_2024_7am_full.csv.gz"]), (2025, ["props_2025_7am_extra.csv.gz"])):
    pr = pd.concat([pd.read_csv(os.path.join(D, x)) for x in files]); tt = pr[(pr.market == "totals") & (pr.label == "Over")].groupby(["week", "game_id"]).point.median()
    syn = pickle.load(open(f"{C}/synth_{SEASON}.pkl", "rb")); r = {k: [] for k in ("market total", "props proj sum", "synth sim P(top)")}
    for wk, d in sorted(syn.items()):
        P, M = d["P"], d["M"]; games = sorted({P[i]["game"] for i in P}); full = {g8: g for g in tt.loc[wk].index for g8 in [g[:8]]} if wk in tt.index.get_level_values(0) else {}
        if not all(g in full for g in games): continue
        real = np.array([sum(P[i]["act"] for i in P if P[i]["game"] == g) for g in games]); top = int(real.argmax())
        G = np.stack([sum(M[i].astype(float) for i in P if P[i]["game"] == g) for g in games]); ptop = np.bincount(G.argmax(0), minlength=len(games)) / G.shape[1]
        sig = {"market total": np.array([tt.loc[(wk, full[g])] for g in games]), "props proj sum": np.array([sum(P[i]["proj"] for i in P if P[i]["game"] == g) for g in games]), "synth sim P(top)": ptop}
        for k, v in sig.items(): r[k].append(1 + int((v > v[top]).sum()))
    for k, v in r.items(): rep(f"{SEASON} {k}", v)
