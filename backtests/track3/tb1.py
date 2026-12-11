"""TB1: field-aware tie-break within the top tier. From the k3 order take the top K (30 / 60) lineups, re-rank them by summed projected
ownership (low first = leverage, or high first = chalk), then build t3x4+8 with the 35% cap. Pools: 2024-25 single (avg s11) and union
(s11/13/17); 2026 PR-41 single (3 sims) and 3-sim union. Real Millys."""
import os, sys, glob, gzip, csv, pickle, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import tot, select  # noqa
B = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, B + "/sabersim"); import ssload  # noqa
def ent(L, sc):
    kk = select(L, sc, 50); return np.r_[np.repeat(np.asarray(kk[:3]), 4), np.asarray(kk[3:11])]
def arms(L, T, Pl):
    k3 = T.mean(0) + 3 * T.std(0); own = np.array([sum(float(Pl[i].get("own") or 0) if Pl[i].get("own") == Pl[i].get("own") else 0 for i in c) for c in L]); out = {"k3": ent(L, k3)}
    rk = np.argsort(np.argsort(-k3))
    for K in (30, 60):
        top = rk < K; base = -rk.astype(float)
        for nm, sgn in (("low", -1), ("chalk", 1)):
            sc = np.where(top, 1e6 + sgn * own, base); out[f"{nm}{K}"] = ent(L, sc)
    return out
def score(e, av, fp):
    N = len(fp); t01, t1 = fp[::-1][max(int(N * .001) - 1, 0)], fp[::-1][int(N * .01) - 1]; x = av[e]
    return dict(top01=int((x >= t01).sum()), top1=int((x >= t1).sum()), pct=float(np.mean(np.searchsorted(fp, x) / N)))
rows = []; GL = "/home/user/gridiron-sim/backtests/track3/gen/lab"
for f in sorted(glob.glob("/home/user/t375labs/lab_*.pkl")):
    cid = os.path.basename(f)[4:-4]; l = pickle.load(open(f, "rb")); Pl = l["P"]; fp = np.sort(np.asarray(l["pts"]))
    ps = [f"{GL}/genlab_{cid}_{s}_400_avg.pkl" for s in (11, 13, 17)]
    if not all(os.path.exists(p) for p in ps): continue
    C = [[tuple(sorted(c)) for c in pickle.load(open(p, "rb"))["cands"]] for p in ps]; M = {i: np.asarray(l["X"][i]["avg"], float) for i in l["X"]}
    for pn, L in (("single", C[0]), ("union", list(dict.fromkeys(C[0] + C[1] + C[2])))):
        T = tot(L, M); av = np.array([sum(Pl[i]["act"] or 0 for i in c) for c in L])
        for a, e in arms(L, T, Pl).items(): rows.append(dict(yr=str(l["date"])[:4], sl=cid, pool=pn, arm=a, **score(e, av, fp)))
ix = [r for r in ssload.index() if "Main" in r["slate_name"] and r["date"] >= "2026-09-01"]; big = {}
for r in ix:
    if r["date"] not in big or int(r["entries"]) > int(big[r["date"]]["entries"]): big[r["date"]] = r
for d, r in sorted(big.items()):
    W = (pd.Timestamp(d) - pd.Timestamp("2026-09-13")).days // 7 + 1
    if not 3 <= W <= 13: continue
    z = ssload.field(r); fp = np.sort(z["pts"]); sp = list(csv.DictReader(gzip.open(os.path.join(ssload.ROOT, "players", os.path.basename(r["slate_dir"]) + ".csv.gz"), "rt")))
    dkid = {(p["name"], p["team"]): str(p["dk_id"]) for p in sp}; ra = {dkid[(p["name"], p["team"])]: float(p["actual"]) for p in z["pl"] if (p["name"], p["team"]) in dkid and p.get("actual") is not None and p["actual"] == p["actual"]}
    pools = {sd: [tuple(sorted(c)) for c in pickle.load(open(f"/home/user/lab26_{sd}/gen/lab/genlab_{W}_7_400_f100_live.pkl", "rb"))["cands"]] for sd in ("s7", "s11", "s13")}
    U = list(dict.fromkeys(pools["s7"] + pools["s11"] + pools["s13"]))
    for sd in pools:
        l = pickle.load(open(f"/home/user/lab26_{sd}/lab_{W}.pkl", "rb")); M = {i: l["X"][i]["f100"] for i in l["X"]}; Pl = l["P"]
        for pn, L in (("single", pools[sd]), ("union", U)):
            T = tot(L, M); av = np.array([sum(ra.get(i, Pl[i]["act"] or 0) for i in c) for c in L])
            for a, e in arms(L, T, Pl).items(): rows.append(dict(yr="2026", sl=f"{W}", pool=pn, arm=a, **score(e, av, fp)))
D = pd.DataFrame(rows); D.to_pickle("/home/user/stk/tb1.pkl")
print(D.groupby(["pool", "arm", "yr"])[["top01", "top1", "pct"]].mean().round(3).unstack().to_string())
