"""UN1: bigger pool via union. For each 2026 wk 3-13 slate the three PR-41 f100 pools (sims s7/s11/s13, 400 cands each) are merged
(~1,200 distinct lineups); each sim's own matrix then picks the t3x4+8 20 from the union vs from its own pool. Real main Milly."""
import os, sys, gzip, csv, pickle, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import tot, select  # noqa
B = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, B + "/sabersim"); import ssload  # noqa
ix = [r for r in ssload.index() if "Main" in r["slate_name"] and r["date"] >= "2026-09-01"]; big = {}
for r in ix:
    if r["date"] not in big or int(r["entries"]) > int(big[r["date"]]["entries"]): big[r["date"]] = r
rows = []
for d, r in sorted(big.items()):
    W = (pd.Timestamp(d) - pd.Timestamp("2026-09-13")).days // 7 + 1
    if not 3 <= W <= 13: continue
    z = ssload.field(r); fp = np.sort(z["pts"]); N = len(fp); t01, t1, t10 = fp[::-1][int(N * .001) - 1], fp[::-1][int(N * .01) - 1], fp[::-1][9]
    sp = list(csv.DictReader(gzip.open(os.path.join(ssload.ROOT, "players", os.path.basename(r["slate_dir"]) + ".csv.gz"), "rt")))
    dkid = {(p["name"], p["team"]): str(p["dk_id"]) for p in sp}; ra = {dkid[(p["name"], p["team"])]: float(p["actual"]) for p in z["pl"] if (p["name"], p["team"]) in dkid and p.get("actual") is not None and p["actual"] == p["actual"]}
    pools = {sd: pickle.load(open(f"/home/user/lab26_{sd}/gen/lab/genlab_{W}_7_400_f100_live.pkl", "rb"))["cands"] for sd in ("s7", "s11", "s13")}
    U = list(dict.fromkeys(tuple(sorted(c)) for sd in pools for c in pools[sd]))
    for sd in pools:
        l = pickle.load(open(f"/home/user/lab26_{sd}/lab_{W}.pkl", "rb")); M = {i: l["X"][i]["f100"] for i in l["X"]}; Pl = l["P"]
        for nm, L in (("own", [tuple(sorted(c)) for c in pools[sd]]), ("union", U)):
            T = tot(L, M); av = np.array([sum(ra.get(i, Pl[i]["act"] or 0) for i in c) for c in L])
            for rule, sc in (("k3", T.mean(0) + 3 * T.std(0)), ("p99", np.percentile(T, 99, 0))):
              kk = select(L, sc, 50); e = av[np.r_[np.repeat(np.asarray(kk[:3]), 4), np.asarray(kk[3:11])]]
              rows.append(dict(W=W, sd=sd, pool=nm + ":" + rule, n=len(L), gap10=av.max() - t10, pool01=int((av >= t01).sum()), top01=int((e >= t01).sum()), top1=int((e >= t1).sum()), pct=float(np.mean(np.searchsorted(fp, e) / N))))
    print(W, flush=True)
D = pd.DataFrame(rows); D.to_pickle("/home/user/stk/un4_.pkl"); print(D.groupby("pool")[["n", "gap10", "pool01", "top01", "top1", "pct"]].mean().round(3).to_string())
D.to_pickle("/home/user/stk/un4.pkl")
X = D.groupby(["W", "pool"])[["top01", "top1", "pct", "gap10"]].mean().unstack()
for m in ("top01", "top1", "pct", "gap10"): d = X[m]["union:p99"] - X[m]["own:k3"]; print(m, f"{d.mean():+.3f} (t {d.mean() / max(d.std(ddof=1), 1e-9) * np.sqrt(len(d)):.1f}, up {int((d > 0).sum())} down {int((d < 0).sum())})")
