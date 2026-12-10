"""T3-165 grader: props-weight arms (b55 old blend / f67 live .85 / f100 props-only) on REGENERATED 2026 wk 3-13 pools (Q524b rule:
the arm drives both generation and selection). Per sim seed (s7/s11/s13 as-of 10k, gen seed 7) x arm x week, scored on the real 2026
SaberSim-archive main Milly (DK actuals solved from lineup totals): pool best vs the Milly 10th, pool lineups >= Milly top-0.1% line, and
the entered 20 (q4 and t3x4+8 from the k3 kept-50) as top-1% / top-0.1% entries and mean field pct. Re-draw control: s7 vs s11 vs s13."""
import os, sys, gzip, csv, glob, pickle, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import tot, select  # noqa
B = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, B + "/sabersim"); import ssload  # noqa
from q506_sel import q4
ix = [r for r in ssload.index() if "Main" in r["slate_name"] and r["date"] >= "2026-09-01"]; big = {}
for r in ix:
    if r["date"] not in big or int(r["entries"]) > int(big[r["date"]]["entries"]): big[r["date"]] = r
wk = {(pd.Timestamp(d) - pd.Timestamp("2026-09-13")).days // 7 + 1: r for d, r in big.items()}
ARMS = os.environ.get("ARMS", "b55,f67,f100").split(","); rows = []
for W in range(3, 14):
    r = wk[W]; z = ssload.field(r); pl = z["pl"]; fp = np.sort(z["pts"])[::-1]; N = len(fp)
    t10, t01, t1 = fp[9], fp[max(int(N * .001) - 1, 0)], fp[max(int(N * .01) - 1, 0)]
    sp = list(csv.DictReader(gzip.open(os.path.join(ssload.ROOT, "players", os.path.basename(r["slate_dir"]) + ".csv.gz"), "rt")))
    dkid = {(p["name"], p["team"]): str(p["dk_id"]) for p in sp}; ra = {}
    for p in pl:
        k = dkid.get((p["name"], p["team"]))
        if k and p.get("actual") == p.get("actual") and p.get("actual") is not None: ra[k] = float(p["actual"])
    asc = np.sort(z["pts"])
    for sd in ("s7", "s11", "s13"):
        lab = pickle.load(open(f"/home/user/lab26_{sd}/lab_{W}.pkl", "rb")); Pl = lab["P"]
        def A(c): return sum(ra.get(i, Pl[i]["act"] or 0) for i in c)
        for a in ARMS:
            f = f"/home/user/lab26_{sd}/gen/lab/genlab_{W}_7_400_{a.split(':')[0]}_{(a.split(':')+['live'])[1]}.pkl"
            if not os.path.exists(f): continue
            L = pickle.load(open(f, "rb"))["cands"]; M = {i: lab["X"][i][a.split(":")[0]] for i in lab["X"]}
            T = tot(L, M); k3 = T.mean(0) + 3 * T.std(0); av = np.array([A(c) for c in L]); kk = select(L, k3, 50)
            row = dict(W=W, seed=sd, arm=a, gap10=av.max() - t10, pool01=int((av >= t01).sum()), pool1=int((av >= t1).sum()))
            for sn, ix_ in (("q4", q4(L, k3, Pl)), ("t3", np.r_[np.repeat(np.asarray(kk[:3]), 4), np.asarray(kk[3:11])])):
                e = av[ix_]; row[f"{sn}_01"] = int((e >= t01).sum()); row[f"{sn}_1"] = int((e >= t1).sum())
                row[f"{sn}_pct"] = float(np.mean(np.searchsorted(asc, e) / N)); row[f"{sn}_best"] = float(e.max() - t10)
            rows.append(row); print(row, flush=True)
D = pd.DataFrame(rows); D.to_pickle(os.environ.get("OUT", "/home/user/sep/q26g.pkl"))
cols = ["gap10", "pool01", "pool1", "q4_01", "q4_1", "q4_pct", "t3_01", "t3_1", "t3_pct", "t3_best"]
print(D.groupby("arm")[cols].mean().round(3).to_string()); print(D.groupby(["seed", "arm"])[["pool01", "q4_1", "t3_1", "t3_pct"]].mean().round(3).to_string())
for a in ARMS[1:]:
    X = D.pivot_table(index=["W", "seed"], columns="arm", values=cols)
    for c in cols:
        d = (X[c][a] - X[c][ARMS[0]]).groupby(level=0).mean().dropna()
        if len(d) > 2: print(f"{a}-{ARMS[0]} {c}: {d.mean():+.3f} (t {d.mean() / max(d.std(ddof=1), 1e-9) * np.sqrt(len(d)):.1f}, weeks up {int((d > 0).sum())}/{len(d)})")
