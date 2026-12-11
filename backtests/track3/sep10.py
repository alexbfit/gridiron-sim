"""SEP10 (T3-182): RB scale. SaberSim spreads RB means wider than CALIB'd props (2024 fit ss = -2.05 + 1.227 cal; 2025 -1.42 + 1.129).
Arms (SS base elsewhere): pRBs = RBs at -2.05 + 1.227*cal (2024 fit), pRBh = half that stretch (-1.03 + 1.114*cal), pRBcp = pRBc but
partial RBs (raw < .6 SS, rush-only lines) keep SS (diagnostic upper bound), pcalS = all positions CALIB'd + RB 2024 stretch (deployable form).
Reference arms ss / pRBc / pcal come from sep10.pkl (same draws, same sample).
SEP9 (T3-181): the 2024-25 lab 'props' means are the RAW line formula (t340_build), not live's jobs/props.py CALIB (a + b*raw).
Arms on the SS base: props (raw, all positions), pcal (CALIB applied, all positions), pRBc (only RBs swapped, CALIB'd), d1 + ss2 draws.
SEP8: where does SaberSim beat 7 AM props in 2024-25? Arms on the SS base: swap in the props mean for ONE position (QB/RB/WR/TE)
only, d1 draws + ss2 re-draw. Positive = props better than SS for that position.
SEP7 (hold-out for T3-164): separation on the 2024-25 Milly labs (t375: SS ladders; means ss = SaberSim, props = 7 AM props where
complete else SS, avg = 50/50), 30K real entries, same metric. Also the 3 independent draw sets (a1 lab draws, ss2/ss3 re-draws) as a
re-draw control. Does props-only beat SaberSim's means on propped players in 2024-25 too?"""
import os, sys, glob, pickle, numpy as np, pandas as pd
from scipy.stats import mannwhitneyu
B = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, B + "/sabersim"); import ssload  # noqa
CALIB = {"QB": (-2.24, 1.127), "RB": (1.41, 1.039), "WR": (0.30, 1.064), "TE": (0.24, 1.067)}  # jobs/props.py
idx = {r["contest_id"]: r for r in ssload.index()}; rows = []
for f in sorted(glob.glob("/home/user/t375labs/lab_*.pkl")):
    cid = os.path.basename(f)[4:-4]; l = pickle.load(open(f, "rb")); z = ssload.field(idx[cid]); pl = z["pl"]
    assert all(pl[i]["name"] == l["P"][i]["name"] for i in list(l["P"])[:20])
    d = np.load(f"/home/user/draws/t375/draws_{cid}.npz", allow_pickle=True); col = {int(k): j for j, k in enumerate(d["ids"])}
    R = z["P"]; pts = np.asarray(z["pts"]); s = np.random.default_rng(0).choice(len(R), min(len(R), 30000), replace=False); R, rp = R[s], pts[s]
    top01 = np.sort(pts)[::-1][max(int(len(pts) * .001) - 1, 0)]; ok = np.array([all(int(u) in l["X"] for u in row) for row in R]); R, rp = R[ok], rp[ok]; hit = rp >= top01
    keys = sorted({int(u) for u in R.ravel()}); cj = {k: j for j, k in enumerate(keys)}; J = np.vectorize(cj.get)(R)
    for arm in ("pRBs", "pRBh", "pRBcp", "pcalS"):
        for ds in ("d1", "ss2"):
            X = []
            for k in keys:
                pos = l["P"][k]["pos"]; part = pos == "RB" and l["P"][k]["props_mean"] < .6 * l["P"][k]["proj"]
                use = l["P"][k]["has_props"] and (arm == "pcalS" or (arm != "pcalS" and pos == "RB")) and not (arm == "pRBcp" and part)
                base = np.asarray(l["X"][k]["props" if use else "ss"], np.float32)
                if use and arm != "props":
                    a, b = CALIB[pos]; raw = float(l["P"][k]["props_mean"]); m = a + b * raw
                    if pos == "RB" and arm in ("pRBs", "pcalS"): m = -2.05 + 1.227 * m
                    if pos == "RB" and arm == "pRBh": m = -1.025 + 1.1135 * m
                    base = base * (max(.1, m) / max(raw, .1))
                if ds == "d1" or k not in col: X.append(base); continue
                x = d[ds][:, col[k]].astype(np.float32); X.append(x * (float(base.mean()) / max(float(x.mean()), 1e-6)) if x.mean() > 0 else base)
            X = np.stack(X); S = X[J[:, 0]].copy()
            for c in range(1, 9): S += X[J[:, c]]
            bar = np.quantile(S, .999, axis=0); p = (S >= bar[None, :]).mean(1)
            rows.append(dict(cid=cid, yr=str(l["date"])[:4], arm=arm, ds=ds, nhit=int(hit.sum()), sep=p[hit].mean() / max(p[~hit].mean(), 1e-9), auc=mannwhitneyu(p[hit], p[~hit]).statistic / (hit.sum() * (~hit).sum())))
    print(cid, flush=True)
D = pd.concat([pd.DataFrame(rows), pd.read_pickle("/home/user/sep/sep9.pkl")]); D.to_pickle("/home/user/sep/sep10.pkl")
G = D.groupby(["cid", "yr", "arm"])[["sep", "auc"]].mean().reset_index()
print(G.groupby(["yr", "arm"])[["sep", "auc"]].agg(["mean", "median"]).round(3).to_string())
for yr in ("2024", "2025"):
    P = G[G.yr == yr].pivot(index="cid", columns="arm", values="auc"); Q = G[G.yr == yr].pivot(index="cid", columns="arm", values="sep")
    for a, b in (("pRBs", "ss"), ("pRBh", "ss"), ("pRBcp", "ss"), ("pRBs", "pRBc"), ("pRBcp", "pRBc"), ("pcalS", "ss"), ("pcalS", "pcal")):
        d = P[a] - P[b]; e = Q[a] - Q[b]; print(yr, a, "-", b, f"auc {d.mean():+.4f} (t {d.mean() / d.std(ddof=1) * np.sqrt(len(d)):.1f}) sep {e.mean():+.3f} (t {e.mean() / e.std(ddof=1) * np.sqrt(len(e)):.1f}) n {len(d)}")
