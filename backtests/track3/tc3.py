"""TC3: same-draw odds calibration (what a contest sim reports). Per draw, bar = 99.9th / 99th pct of the sim totals of 20K real field
lineups in that draw; P = share of draws our lineup clears it. Compare mean P vs actual real top-0.1% / top-1% hit rate for pool,
kept-50, entered, and for real field lineups split by our sim P decile (calibration curve). Also a shrink arm: each lineup's draws
pulled toward the draw's field mean by f (x' = fm + f (x - fm)), f fitted on wk 3-8 field calibration, held out wk 9-13."""
import os, sys, gzip, csv, pickle, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import tot, select  # noqa
B = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, B + "/sabersim"); import ssload  # noqa
ix = [r for r in ssload.index() if "Main" in r["slate_name"] and r["date"] >= "2026-09-01"]; big = {}
for r in ix:
    if r["date"] not in big or int(r["entries"]) > int(big[r["date"]]["entries"]): big[r["date"]] = r
rows, cal = [], []
for d, r in sorted(big.items()):
    W = (pd.Timestamp(d) - pd.Timestamp("2026-09-13")).days // 7 + 1
    if not 3 <= W <= 13: continue
    z = ssload.field(r); pts = np.asarray(z["pts"], float); fp = np.sort(pts); N = len(fp); t01, t1 = fp[::-1][int(N * .001) - 1], fp[::-1][int(N * .01) - 1]
    sp = list(csv.DictReader(gzip.open(os.path.join(ssload.ROOT, "players", os.path.basename(r["slate_dir"]) + ".csv.gz"), "rt")))
    dk = {(p["name"], p["team"]): str(p["dk_id"]) for p in sp}; ids = [dk.get((p["name"], p["team"])) for p in z["pl"]]
    ra = {ids[k]: float(p["actual"]) for k, p in enumerate(z["pl"]) if ids[k] and p["actual"] == p["actual"]}
    s = np.random.default_rng(W).choice(len(z["P"]), 20000, replace=False)
    for sd in ("s7", "s11", "s13"):
        l = pickle.load(open(f"/home/user/lab26_{sd}/lab_{W}.pkl", "rb")); M = {i: np.asarray(l["X"][i]["f100"], np.float32)[:5000] for i in l["X"]}
        Fd = [tuple(ids[int(u)] for u in z["P"][k]) for k in s]; ok = np.array([all(i in M for i in c) for c in Fd]); Fd = [c for c, o in zip(Fd, ok) if o]; fa = pts[s][ok]
        TF = tot(Fd, M); fm = TF.mean(1, keepdims=True)
        L = [tuple(c) for c in pickle.load(open(f"/home/user/lab26_{sd}/gen/lab/genlab_{W}_7_400_f100_live.pkl", "rb"))["cands"] if all(i in M for i in c)]
        T = tot(L, M); k3 = T.mean(0) + 3 * T.std(0); kk = select(L, k3, 50); ent = list(np.r_[np.repeat(kk[:3], 4), kk[3:11]])
        av = np.array([sum(ra.get(i, 0) for i in c) for c in L])
        for f in (1.0, .95, .9, .85):
            TFf = fm + f * (TF - fm); Tf = fm + f * (T - fm)
            b01 = np.quantile(TFf, .999, axis=1, keepdims=True); b1 = np.quantile(TFf, .99, axis=1, keepdims=True)
            for grp, J in (("pool", list(range(len(L)))), ("kept50", kk), ("entered", ent)):
                rows.append(dict(W=W, sd=sd, f=f, grp=grp, n=len(J), p01=float((Tf[:, J] >= b01).mean(0).sum()), h01=int((av[J] >= t01).sum()), p1=float((Tf[:, J] >= b1).mean(0).sum()), h1=int((av[J] >= t1).sum())))
            if sd == "s7":
                pf = (TFf >= b1).mean(0); q = np.quantile(pf, [.9, .99])
                for lab, m in (("f_top10%", pf >= q[0]), ("f_top1%", pf >= q[1])):
                    cal.append(dict(W=W, f=f, grp=lab, n=int(m.sum()), p1=float(pf[m].sum()), h1=int((fa[m] >= t1).sum())))
    print(W, flush=True)
D = pd.DataFrame(rows); C = pd.DataFrame(cal); D.to_pickle("/home/user/dd/tc3.pkl"); C.to_pickle("/home/user/dd/tc3c.pkl")
for hold, nm in ((lambda w: w <= 8, "fit wk3-8"), (lambda w: w >= 9, "hold wk9-13")):
    G = D[D.W.map(hold)].groupby(["grp", "f"])[["n", "p01", "h01", "p1", "h1"]].sum(); G["r01"] = G.p01 / G.h01.clip(lower=.5); G["r1"] = G.p1 / G.h1.clip(lower=.5)
    print("---", nm); print(G.round(2).to_string())
    H = C[C.W.map(hold)].groupby(["grp", "f"])[["n", "p1", "h1"]].sum(); H["r1"] = H.p1 / H.h1.clip(lower=.5); print(H.round(2).to_string())
