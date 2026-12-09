"""T3-146 (Q409): where do SaberSim's pre-lock means beat our blend? 2026 main wk 3-13 (biggest Milly per date).
Per player: our blend proj, SS proj, actual (pool act), real top-1% exposure (share of the real Milly top-1% lineups holding him).
Groups: position, salary tier, our props coverage (props mean present or not), injury tag (Q/D), favorite/dog by SS team share.
Metrics by group: MAE, bias, within-slate-position Spearman vs actual, and Spearman vs top-1% exposure."""
import os, sys, re, numpy as np, pandas as pd
B = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, B + "/sabersim"); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ssload, t3lib
from scipy.stats import spearmanr
nm = lambda s: re.sub(r"[^a-z]", "", re.sub(r"\b(jr|sr|ii|iii|iv)\b\.?", "", str(s).lower())); TM = {"LAR": "LA", "WSH": "WAS", "JAC": "JAX"}; t = lambda x: TM.get(x, x)
ix = [r for r in ssload.index() if "Main" in r["slate_name"] and r["date"].startswith("2026-")]; big = {}
for r in ix:
    if r["date"] not in big or int(r["entries"]) > int(big[r["date"]]["entries"]): big[r["date"]] = r
rows = []
for date, r in sorted(big.items()):
    W = (pd.Timestamp(date) - pd.Timestamp("2026-09-13")).days // 7 + 1
    if not 3 <= W <= 13: continue
    b, P, M = t3lib.week(W); z = ssload.field(r); pl = z["pl"]; pts = np.asarray(z["pts"]); F = np.asarray(z["P"])
    top1 = np.sort(pts)[::-1][max(0, int(len(pts) * .01) - 1)]; T1 = F[pts >= top1]; expo = np.bincount(T1.ravel(), minlength=len(pl)) / max(len(T1), 1)
    key = {(("dst" + t(p["team"])) if p["pos"] == "DST" else (nm(p["name"]), t(p["team"]))): u for u, p in enumerate(pl)}
    for i, p in P.items():
        if p.get("act") is None or not (p.get("proj") or 0) > 0: continue
        u = key.get(("dst" + t(p["team"])) if p["pos"] == "DST" else (nm(p["name"]), t(p["team"])))
        if u is None or not pl[u]["proj"] == pl[u]["proj"]: continue
        rows.append(dict(W=W, pos=p["pos"], team=t(p["team"]), sal=p["salary"], ours=p["proj"], ss=pl[u]["proj"], act=p["act"], expo=expo[u],
                         props=p.get("props") is not None, tag=(p.get("status") or "") in ("Q", "D")))
D = pd.DataFrame(rows); D = D[(D.ours >= 3) | (D.ss >= 3)]
D["tier"] = pd.cut(D.sal, [0, 4000, 5500, 7000, 20000], labels=["<4k", "4-5.5k", "5.5-7k", "7k+"])
tm = D[D.pos.isin(["QB", "RB", "WR", "TE"])].groupby(["W", "team"]).ss.sum(); D["teamss"] = [tm.get((w, x), np.nan) for w, x in zip(D.W, D.team)]
D["fav"] = np.where(D.teamss >= D.groupby("W").teamss.transform("median"), "high team proj", "low team proj")
def sp(g, col):
    v = [spearmanr(h[col], h["act"])[0] for _, h in g.groupby(["W", "pos"]) if len(h) >= 5]; return np.nanmean(v) if v else np.nan
def se(g, col):
    v = [spearmanr(h[col], h["expo"])[0] for _, h in g.groupby(["W", "pos"]) if len(h) >= 5 and h.expo.std() > 0]; return np.nanmean(v) if v else np.nan
out = []
for gname in ("pos", "tier", "props", "tag", "fav"):
    for k, g in D.groupby(gname, observed=True):
        out.append(dict(group=gname, val=str(k), n=len(g), mae_ours=(g.ours - g.act).abs().mean(), mae_ss=(g.ss - g.act).abs().mean(), bias_ours=(g.act - g.ours).mean(), bias_ss=(g.act - g.ss).mean(),
                        sp_ours=sp(g, "ours"), sp_ss=sp(g, "ss"), top1sp_ours=se(g, "ours"), top1sp_ss=se(g, "ss"), gap_ours_minus_ss=(g.ours - g.ss).mean()))
O = pd.DataFrame(out); pd.set_option("display.width", 250); print(O.round(3).to_string(index=False))
print("all: MAE ours", round((D.ours - D.act).abs().mean(), 3), "ss", round((D.ss - D.act).abs().mean(), 3), "| sp ours", round(sp(D, "ours"), 3), "ss", round(sp(D, "ss"), 3), "| top1 sp ours", round(se(D, "ours"), 3), "ss", round(se(D, "ss"), 3))
D.to_pickle(f"{t3lib.C}/q409.pkl")
