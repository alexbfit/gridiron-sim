"""Q239 (GT): Showdown game selection. Per real 2024 contest (53), our near97 u2 150 top-1% rate (x field) and prize ROI (draw halves a+b from q236 base)
vs pre-lock game features: |spread|, total, SS own concentration (HHI of proj_own), our-proj vs salary disagreement (1 - Spearman), our-vs-SS proj disagreement.
Fit sign on odd-indexed games, check on even."""
import os, sys, pickle, csv, numpy as np, pandas as pd
from scipy.stats import spearmanr
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
import sdload
C = sdload.CACHE; R = {h: pickle.load(open(f"{C}/q236_ours+{h}.pkl", "rb")) for h in "ab"}
FEE = {r["contest_id"]: float(r["entry_fee"]) for r in csv.DictReader(open(os.path.join(sdload.ROOT, "contests_index.csv")))}
G = pickle.load(open(os.path.join(paths.cache("showdown"), "props_synthk2_2024.pkl"), "rb"))
GM = pd.read_csv("/home/user/ext/games.csv"); GM = GM[GM.season == 2024]
TF = {"LA": "LAR", "JAC": "JAX", "WSH": "WAS"}
rows = []
for z in sdload.load():
    if not z.get("g"): continue
    rec = {h: next(x for x in R[h]["150 base u2"] if x["cid"] == z["cid"]) for h in "ab"}
    top1 = sum(rec[h]["top1"] for h in "ab") / 2; prize = sum(rec[h]["prize"] for h in "ab") / 2; fee = FEE.get(z["cid"], FEE.get(str(z["cid"]), 3.0)) * 150
    ss = z["ss"]; own = np.array([float(r["proj_own_mme"]) for r in ss if r["proj_own_mme"] and r["roster_pos"] != "CPT"]); own = own / own.sum() if len(own) else own
    v = G[z["g"]]; pl = [p for p in v["pl"]]; sal = {}
    for r in ss:
        if r["roster_pos"] != "CPT" and r["salary"]: sal[(r["name"], r["team"])] = int(r["salary"])
    ours = [(p["proj"], sal.get((p["name"], p["team"])), ) for p in pl]; ours = [(a, b) for a, b in ours if b]
    ssp = {(r["name"], r["team"]): float(r["proj"]) for r in ss if r["proj"] and r["roster_pos"] != "CPT"}
    pair = [(p["proj"], ssp[(p["name"], p["team"])]) for p in pl if (p["name"], p["team"]) in ssp]
    t = sorted({TF.get(x, x) for x in z["teams"]}) if z.get("teams") else []
    g = GM[(GM.home_team.isin(t)) & (GM.away_team.isin(t))]; g = g.iloc[(abs(pd.to_datetime(g.gameday) - pd.to_datetime(str(z["date"])[:10]))).argsort()[:1]] if len(g) else g
    rows.append(dict(cid=z["cid"], NF=z["NF"], ratio=top1 / 1.5, roi=prize / fee - 1, spread=abs(float(g.spread_line.iloc[0])) if len(g) else np.nan,
                     total=float(g.total_line.iloc[0]) if len(g) else np.nan, hhi=float((own ** 2).sum()) if len(own) else np.nan,
                     sal_dis=1 - spearmanr(*zip(*ours))[0], ss_dis=1 - spearmanr(*zip(*pair))[0] if len(pair) > 5 else np.nan))
D = pd.DataFrame(rows).reset_index(drop=True); D["half"] = D.index % 2
print(f"games {len(D)}; mean ratio {D.ratio.mean():.2f} (top-1% rate / 1%), games >= 1.5x: {(D.ratio >= 1.5).sum()}, mean ROI {D.roi.mean():+.2f}")
for f in ("spread", "total", "hhi", "sal_dis", "ss_dis", "NF"):
    c = [spearmanr(D[D.half == h][f], D[D.half == h].ratio, nan_policy="omit")[0] for h in (0, 1)]
    q = D[f] >= D[f].median(); print(f"{f:8} Spearman with ratio half0 {c[0]:+.2f} half1 {c[1]:+.2f} | top half by {f}: ratio {D[q].ratio.mean():.2f} ROI {D[q].roi.mean():+.2f}; bottom ratio {D[~q].ratio.mean():.2f} ROI {D[~q].roi.mean():+.2f}")
D.to_csv(f"{C}/q239.csv", index=False)
