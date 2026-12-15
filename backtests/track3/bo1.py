"""BO1 (12/15, post-reset boom focus): who calls cheap fill-in booms better on 2026 wk 3-13, our sim or SaberSim's percentiles?
Universe: RB/WR/TE <= $7K with our or SS mean >= 3, real 2026 main Millys (SS players file: ladder p25..p99 + actual).
Targets: value boom act >= max(15, 4 x salary/1000); relative boom act >= max(15, 2 x own mean).
Scores: ours = share of our f100 10k draws (lab26, 3 sims averaged) >= target; ss = P from SS ladder (t375_build qf, tails extended);
oursSSm = our draw shape rescaled to SS's mean (mean vs shape split); ssOm = SS ladder rescaled to our mean; mix = average of ours and ss.
AUC pooled + per-week paired, Brier, and calibration by quintile."""
import os, sys, gzip, csv, pickle, numpy as np, pandas as pd
from sklearn.metrics import roc_auc_score
B = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, B + "/sabersim"); import ssload  # noqa
U = np.array([.001, .25, .5, .75, .85, .95, .99, .9995])
def ladder(p):
    q = [p["p25"], p["p50"], p["p75"], p["p85"], p["p95"], p["p99"]]; q0 = max(0.0, q[0] - 1.5 * (q[1] - q[0]))
    return np.maximum.accumulate(np.array([q0] + q + [q[-1] + (q[-1] - q[-3])]))
def p_over(y, t, scale=1.0): return float(1 - np.interp(t, y * scale, U, left=0.0, right=1.0))
ix = [r for r in ssload.index() if "Main" in r["slate_name"] and r["date"] >= "2026-09-01"]; big = {}
for r in ix:
    if r["date"] not in big or int(r["entries"]) > int(big[r["date"]]["entries"]): big[r["date"]] = r
rows = []
for d, r in sorted(big.items()):
    W = (pd.Timestamp(d) - pd.Timestamp("2026-09-13")).days // 7 + 1
    if not 3 <= W <= 13: continue
    z = ssload.field(r); sp = list(csv.DictReader(gzip.open(os.path.join(ssload.ROOT, "players", os.path.basename(r["slate_dir"]) + ".csv.gz"), "rt")))
    dkid = {(p["name"], p["team"]): str(p["dk_id"]) for p in sp}
    labs = [pickle.load(open(f"/home/user/lab26_{sd}/lab_{W}.pkl", "rb")) for sd in ("s7", "s11", "s13")]
    for p in z["pl"]:
        i = dkid.get((p["name"], p["team"]))
        if p["pos"] not in ("RB", "WR", "TE") or p["sal"] > 7000 or i is None or i not in labs[0]["X"] or np.isnan(p["p99"]) or np.isnan(p["actual"]): continue
        X = [np.asarray(l["X"][i]["f100"], float) for l in labs]; om = float(np.mean([x.mean() for x in X])); sm = float(p["proj"])
        if max(om, sm) < 3: continue
        act = float(p["actual"]); y = ladder(p); tv = max(15, 4 * p["sal"] / 1000); tr = max(15, 2 * om)
        rec = dict(W=W, name=p["name"], pos=p["pos"], sal=p["sal"], om=om, sm=sm, act=act, vb=act >= tv, rb=act >= tr)
        for nm, t in (("v", tv), ("r", tr)):
            rec[f"ours_{nm}"] = float(np.mean([(x >= t).mean() for x in X]))
            rec[f"ss_{nm}"] = p_over(y, t)
            rec[f"oursSSm_{nm}"] = float(np.mean([(x * (sm / max(x.mean(), .1)) >= t).mean() for x in X]))
            rec[f"ssOm_{nm}"] = p_over(y, t, om / max(sm, .1))
            rec[f"mix_{nm}"] = (rec[f"ours_{nm}"] + rec[f"ss_{nm}"]) / 2
            rec[f"mean_{nm}"] = om; rec[f"ssmean_{nm}"] = sm
        rows.append(rec)
    print(W, len(rows), flush=True)
D = pd.DataFrame(rows); D.to_pickle("/home/user/dd/bo1.pkl")
print("n", len(D), "value booms", int(D.vb.sum()), "rel booms", int(D.rb.sum()))
for nm, yc in (("v", "vb"), ("r", "rb")):
    print(f"--- {yc}")
    for a in ("ours", "ss", "oursSSm", "ssOm", "mix", "mean", "ssmean"):
        c = f"{a}_{nm}"; auc = roc_auc_score(D[yc], D[c]); wk = D.groupby("W").apply(lambda g: roc_auc_score(g[yc], g[c]) if g[yc].nunique() > 1 else np.nan)
        br = np.mean((D[c] - D[yc]) ** 2) if a not in ("mean", "ssmean") else np.nan
        print(f"{a:8s} AUC {auc:.3f}  wk-mean {wk.mean():.3f}  Brier {br:.4f}  pred {D[c].mean() if a not in ('mean','ssmean') else np.nan:.3f} act {D[yc].mean():.3f}")
    for a in ("ss", "mix", "oursSSm"):
        wa = D.groupby("W").apply(lambda g: roc_auc_score(g[yc], g[f"{a}_{nm}"]) - roc_auc_score(g[yc], g[f"ours_{nm}"]) if g[yc].nunique() > 1 else np.nan).dropna()
        print(f"  {a} - ours per week {wa.mean():+.3f} (t {wa.mean() / wa.std(ddof=1) * np.sqrt(len(wa)):.1f}) up {int((wa > 0).sum())} / down {int((wa < 0).sum())}")
