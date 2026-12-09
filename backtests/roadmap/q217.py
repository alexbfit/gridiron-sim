"""Q217 (roadmap): post-SaberSim ownership. RM44 H2 form (per position softmax of a z(value) + b z(proj), x slots, cap 60) with input
= our blend (pool proj), our baseline (slate_projections method=baseline, final; baseline_2026.csv from Supabase), props-else-baseline,
50/50 blend+baseline, and SaberSim proj (reference). Coefficients refit per position per input on weeks 3-8, held out on 9-13.
Target: real Milly %drafted (RM41 match). Softmax over the matched players of each week x position for every input (same support)."""
import os, sys, re, pickle, numpy as np, pandas as pd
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
        if k not in S.index or (W, k) not in BL.index: continue
        row = S.loc[k]
        if row.actual_own_milly != row.actual_own_milly: continue
        out.append(dict(W=W, pos=p["pos"], sal=p["salary"], blend=p["proj"], base=BL[(W, k)], props=p.get("props") or 0, ssproj=row.proj if row.proj == row.proj else 0,
                        ss=row.proj_own_mme if row.proj_own_mme == row.proj_own_mme else 0, live=p.get("own") or 0, act=row.actual_own_milly))
X = pd.DataFrame(out); X["pb"] = X.props.where(X.props > 0, X.base); X["half"] = (X.blend + X.base) / 2
print(f"matched {len(X)} player-weeks; corr base vs SS proj {np.corrcoef(X.base, X.ssproj)[0, 1]:.3f}, blend vs SS proj {np.corrcoef(X.blend, X.ssproj)[0, 1]:.3f}")
z = lambda a: (a - a.mean()) / (a.std() or 1)
def pred(g, inp, ab):
    pr = g[inp].clip(lower=0.1); v = pr / (g.sal / 1000); e = np.exp(ab[0] * z(v) + ab[1] * z(pr)); return np.minimum(60, 100 * SLOTS[g.pos.iloc[0]] * e / e.sum())
def fit(D, inp, pos):
    G = [g for _, g in D[D.pos == pos].groupby("W")]
    def loss(ab): return -sum((g.act / g.act.sum() * np.log(np.maximum(pred(g, inp, ab) / (100 * SLOTS[pos]), 1e-9))).sum() for g in G)
    return minimize(loss, [1.0, 0.5], method="Nelder-Mead").x
tr, te = X[X.W <= 8], X[X.W >= 9]
for inp in ("blend", "base", "pb", "half", "ssproj"):
    co = {pos: fit(tr, inp, pos) for pos in SLOTS}
    pr = pd.concat([pred(g, inp, co[pos]) for (w, pos), g in te.groupby(["W", "pos"])]).reindex(te.index)
    print(f"{inp:6} hold wk9-13: mae {np.abs(pr - te.act).mean():.2f}  corr {np.corrcoef(pr, te.act)[0, 1]:.3f}   " + " ".join(f"{p} {np.abs(pr - te.act)[te.pos == p].mean():.2f}" for p in SLOTS))
for c in ("live", "ss"):
    print(f"{c:6} hold wk9-13: mae {np.abs(te[c] - te.act).mean():.2f}  corr {np.corrcoef(te[c], te.act)[0, 1]:.3f}")
