"""Q541 (props formula as the ownership input) on the Q534 fit (from Q217): H2 + Q-tag ownership on OUR blend, 2026 wks 3-13. Q217 (roadmap): post-SaberSim ownership. RM44 H2 form (per position softmax of a z(value) + b z(proj), x slots, cap 60) with input
= our blend (pool proj), our baseline (slate_projections method=baseline, final; baseline_2026.csv from Supabase), props-else-baseline,
50/50 blend+baseline, and SaberSim proj (reference). Coefficients refit per position per input on weeks 3-8, held out on 9-13.
Target: real Milly %drafted (RM41 match). Softmax over the matched players of each week x position for every input (same support)."""
import os, sys, re, pickle, numpy as np, pandas as pd
FULL = os.environ.get("FULL") == "1"  # softmax support = every eligible pool player (live-like); loss and grade on matched players only
from scipy.optimize import minimize
B = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, B); import paths  # noqa
SS = f"{B}/fields/sabersim/nfl"; C = paths.cache("weekly"); SLOTS = {"QB": 1, "RB": 2.4, "WR": 3.4, "TE": 1.2, "DST": 1}
nm = lambda s: re.sub(r"[^a-z]", "", re.sub(r"\b(jr|sr|ii|iii|iv)\b\.?", "", str(s).lower()))
bl = pd.read_csv(os.path.join(os.path.dirname(os.path.abspath(__file__)), "baseline_2026.csv"))
bl["k"] = [nm(n) if p != "DST" else "dst" + t for n, p, t in zip(bl.name, bl.pos, bl.team)]; BL = bl.groupby(["W", "k"]).base.mean()
mi = pd.read_csv(f"{SS}/millionaire_index.csv"); mi = mi[mi.slate_name.str.contains("Main") & mi.date.str.startswith("2026")].sort_values("entries").groupby("date").tail(1).sort_values("date")
dates = list(mi.date); out = []
for W in range(3, 14):
    r = mi[mi.date == dates[W - 1]].iloc[0]; f = f"{SS}/players/{os.path.basename(r.slate_dir)}.csv.gz"
    if not os.path.exists(f): continue
    s = pd.read_csv(f); s["k"] = [nm(x) if p != "DST" else "dst" + t for x, p, t in zip(s.name, s.pos, s.team)]; S = s.drop_duplicates("k").set_index("k")
    P = pickle.load(open(f"{C}/pool_{W}_7.pkl", "rb"))["players"]
    for i, p in P.items():
        if not p["proj"] or p["proj"] <= 0 or p["status"] in ("OUT", "IR", "D"): continue
        k = nm(p["name"]) if p["pos"] != "DST" else "dst" + p["team"]
        if k not in S.index or (W, k) not in BL.index or S.loc[k].actual_own_milly != S.loc[k].actual_own_milly:
            if FULL: out.append(dict(W=W, pos=p["pos"], sal=p["salary"], blend=p["proj"], base=np.nan, props=0, ssproj=0, ss=0, live=p.get("own") or 0, act=np.nan, q=float((p.get("status") or "").upper() in ("Q", "D"))))
            continue
        row = S.loc[k]
        out.append(dict(W=W, pos=p["pos"], sal=p["salary"], blend=p["proj"], base=BL[(W, k)], props=p.get("props") or 0, ssproj=row.proj if row.proj == row.proj else 0,
                        ss=row.proj_own_mme if row.proj_own_mme == row.proj_own_mme else 0, live=p.get("own") or 0, act=row.actual_own_milly, q=float((p.get("status") or "").upper() in ("Q", "D"))))
X = pd.DataFrame(out); X["pb"] = X.props.where(X.props > 0, X.base); X["half"] = (X.blend + X.base) / 2
print(f"rows {len(X)}, matched {X.act.notna().sum()}")
z = lambda a: (a - a.mean()) / (a.std() or 1)
def pred(g, inp, ab):
    pr = g[inp].clip(lower=0.1); v = pr / (g.sal / 1000); e = np.exp(ab[0] * z(v) + ab[1] * z(pr) + (ab[2] * g.q if len(ab) > 2 else 0)); return np.minimum(60, 100 * SLOTS[g.pos.iloc[0]] * e / e.sum())
def fit(D, inp, pos, x0=(1.0, 0.5)):
    G = [g for _, g in D[D.pos == pos].groupby("W")]
    def loss(ab): return -sum((g.act.fillna(0) / g.act.sum() * np.log(np.maximum(pred(g, inp, ab) / (100 * SLOTS[pos]), 1e-9))).sum() for g in G)
    return minimize(loss, x0, method="Nelder-Mead").x

import json
print("Q share", X.q.mean().round(3))
tr, te = X[X.W <= 8], X[X.W >= 9]
def ev(D, co, inp="blend"):
    pr = pd.concat([pred(g, inp, co[pos]) for (w, pos), g in D.groupby(["W", "pos"])]).reindex(D.index); mk = D.act.notna(); return np.abs(pr - D.act)[mk].mean(), np.corrcoef(pr[mk], D.act[mk])[0, 1], pr
for name, x0 in (("H2", (1.0, 0.5)), ("H2+Q", (1.0, 0.5, -0.5))):
    co = {pos: fit(tr, "blend", pos, x0) for pos in SLOTS}; m, r, _ = ev(te, co); print(f"{name:5s} fit wk3-8 hold wk9-13: mae {m:.2f} corr {r:.3f}")
tm = te.act.notna(); live = (np.abs(te.live - te.act)[tm].mean(), np.corrcoef(te.live[tm], te.act[tm])[0, 1]); print(f"live  hold: mae {live[0]:.2f} corr {live[1]:.3f}")
co = {pos: [round(float(v), 3) for v in fit(X, "blend", pos, (1.0, 0.5, -0.5))] for pos in SLOTS}; m, r, _ = ev(X, co)
print("final H2+Q on wk3-13:", co, f"in-sample mae {m:.2f} corr {r:.3f}")
json.dump({"form": "per-position softmax of a*z(value) + b*z(proj) + q*[Q/D tag], x slots x 100, cap 60; fit on our blend, 2026 wks 3-13 (roadmap Q534)", "by_pos": {p: dict(a=v[0], b=v[1], q=v[2]) for p, v in co.items()}, "cap": 60.0}, open("/home/user/q182/q534_coef%s.json" % ("_full" if FULL else ""), "w"), indent=1)
co2 = {pos: fit(tr, "blend", pos) for pos in SLOTS}; m, r, pr = ev(te, co2)
for w in (0, .25, .5, .75, 1):
    mix = (w * pr + (1 - w) * te.live)[tm]; print(f"mix {w:.2f} H2 + {1-w:.2f} live: mae {np.abs(mix - te.act[tm]).mean():.2f} corr {np.corrcoef(mix, te.act[tm])[0, 1]:.3f} bias {(mix - te.act[tm]).mean():+.2f}")
for k in (.6, .8, 1.0):
    s_ = pr[tm] * k; print(f"H2 x{k}: mae {np.abs(s_ - te.act[tm]).mean():.2f} bias {(s_ - te.act[tm]).mean():+.2f}")
coF = {pos: [round(float(v), 3) for v in fit(X, "blend", pos)] for pos in SLOTS}; print("final H2 (no Q) wk3-13:", coF)
for D_ in (X, tr, te): D_["pbl"] = D_.props.where(D_.props > 0, D_.blend); D_["mixpb"] = (D_.pbl + D_.blend) / 2
for inp in ("blend", "pbl", "mixpb"):
    co = {pos: fit(tr, inp, pos) for pos in SLOTS}; m, r, pr = ev(te, co, inp); tm_ = te.act.notna()
    print(f"Q541 {inp:6s} hold wk9-13: mae {m:.2f} corr {r:.3f} bias {(pr - te.act)[tm_].mean():+.2f}  props coverage of matched {(te.props[tm_] > 0).mean():.2f}")
