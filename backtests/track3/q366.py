"""T3-136 (Q366): star-out beneficiaries. Split the blend's boost by source, fit a boost shrink on wk 3-8, hold out 9-13.
Baseline = the player's mean blend proj / sim_mean / props over his earlier 2026 pool weeks with no same-position teammate out."""
import os, sys, re, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import *  # noqa
X = pd.read_pickle("/home/user/nfv/q358.pkl"); X = X[X.season == 2026]
tms = X.groupby(["week", "team", "position"]).miss_same.first()
PRE = os.environ.get("PRELOCK") == "1"   # T3-136c: tag star-outs from pre-lock pool status only (fresh OUT/D/IR, star = earlier active proj >= 11)
hist = {}; fresh = {}
for W in range(3, 14):
    b, P, M = week(W)
    for i, p in P.items():
        k = (p["name"], p["pos"], p["team"]); st = p.get("status") or ""
        h = hist.setdefault(k, {"proj": [], "out_prev": True})
        if st in ("OUT", "D", "IR") and not h["out_prev"] and h["proj"] and np.mean(h["proj"]) >= float(os.environ.get("STAR", 11)): fresh[(W, p["team"], p["pos"])] = 1.0
        if st not in ("OUT", "D", "IR") and (p.get("proj") or 0) > 0: h["proj"].append(p["proj"])
        h["out_prev"] = st in ("OUT", "D", "IR")
rows = []
for W in range(3, 14):
    b, P, M = week(W)
    for i, p in P.items():
        if p["pos"] not in ("WR", "TE", "RB") or p.get("act") is None: continue
        t = {"LAR": "LA", "WSH": "WAS"}.get(p["team"], p["team"])
        rows.append(dict(W=W, pid=p["name"] + "|" + p["pos"], pos=p["pos"], proj=p["proj"] or 0, sim=p.get("sim_mean") or np.nan,
                         props=p.get("props") if p.get("props") is not None else np.nan, act=p["act"], msm=fresh.get((W, p["team"], p["pos"]), 0.0) if PRE else float(tms.get((W, t, p["pos"]), 0) or 0)))
D = pd.DataFrame(rows)
base = []
for r in D.itertuples():
    h = D[(D.pid == r.pid) & (D.W < r.W) & (D.msm == 0)]
    base.append((h.proj.mean(), h.sim.mean(), h.props.mean(), h.act.mean(), len(h)) if len(h) else (np.nan,) * 4 + (0,))
D[["b_proj", "b_sim", "b_props", "b_act", "nb"]] = base
B = D[(D.msm >= .15) & (D.proj >= 6) & (D.nb >= 1)].copy()
B["boost"] = B.proj - B.b_proj; B["d_sim"] = B.sim - B.b_sim; B["d_props"] = B.props - B.b_props; B["err"] = B.act - B.proj
B["src"] = np.where(B.props.isna(), "sim-only", np.where(B.d_props.abs() >= 2, "props move", "props flat"))
print(f"beneficiaries n {len(B)} (proj>=6, star share>=.15 out, >=1 baseline week)")
print(B.groupby("src").agg(n=("err", "size"), boost=("boost", "mean"), d_sim=("d_sim", "mean"), d_props=("d_props", "mean"), err=("err", "mean"), act_minus_base=("act", lambda a: 0)).round(2).to_string())
B["lift"] = B.act - B.b_act
print("real lift (act - own baseline actual) by src:", B.groupby("src").lift.mean().round(2).to_dict(), " boost:", B.groupby("src").boost.mean().round(2).to_dict())
fit = B[B.W <= 8]; hold = B[B.W >= 9]
def sse(k, S): return float((((S.b_proj + k * S.boost) - S.act) ** 2).mean())
ks = np.linspace(0, 1.5, 31); kbest = ks[np.argmin([sse(k, fit) for k in ks])]
print(f"fit wk3-8 n {len(fit)}: best k {kbest:.2f}; hold wk9-13 n {len(hold)}: mse k=1 {sse(1, hold):.2f}  k={kbest:.2f} {sse(kbest, hold):.2f}  k=0 {sse(0, hold):.2f}")
print(f"hold bias k=1 {(hold.act - hold.proj).mean():+.2f}  k={kbest:.2f} {(hold.act - (hold.b_proj + kbest * hold.boost)).mean():+.2f}")
for s in B.src.unique():
    f, h = fit[fit.src == s], hold[hold.src == s]
    if len(f) >= 5 and len(h) >= 5:
        kb = ks[np.argmin([sse(k, f) for k in ks])]; print(f"  {s}: fit n {len(f)} k {kb:.2f}; hold n {len(h)} mse k1 {sse(1, h):.2f} kfit {sse(kb, h):.2f}")
B.to_pickle(f"{C}/q366{'_pre' if PRE else ''}.pkl")
