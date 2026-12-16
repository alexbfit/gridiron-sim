"""DK1 (T3-193, Q700): DST tail stretch on PA picks. 2026 wk 3-13, lab26 f100 matrices (3 sims) and their live 400 pools; re-rank by k3
with DST draws stretched x' = m + k (x - m) (k 1.15 / 1.3) vs base, and a re-draw control (base with draws bootstrapped per lineup set:
same marginals and copula, resampled draw rows). Entered t3x4+8; real Milly top-0.1% / top-1% counts and $ on the 277K PA ladder."""
import os, sys, gzip, csv, pickle, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import tot, select  # noqa
B = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, B + "/sabersim"); import ssload  # noqa
zt = np.load("/home/user/lb/pa/contest_171511360.npz"); o = np.argsort(-zt["pts"]); TPAY = zt["pay"][o].astype(float); TN = len(TPAY)
def money(x, fp): fr = 1 - np.searchsorted(fp, x, side="right") / len(fp); return TPAY[np.minimum((fr * TN).astype(int), TN - 1)]
ix = [r for r in ssload.index() if "Main" in r["slate_name"] and r["date"] >= "2026-09-01"]; big = {}
for r in ix:
    if r["date"] not in big or int(r["entries"]) > int(big[r["date"]]["entries"]): big[r["date"]] = r
rows = []
for d, r in sorted(big.items()):
    W = (pd.Timestamp(d) - pd.Timestamp("2026-09-13")).days // 7 + 1
    if not 3 <= W <= 13: continue
    z = ssload.field(r); fp = np.sort(z["pts"]); N = len(fp); t01, t1 = fp[::-1][int(N * .001) - 1], fp[::-1][int(N * .01) - 1]
    sp = list(csv.DictReader(gzip.open(os.path.join(ssload.ROOT, "players", os.path.basename(r["slate_dir"]) + ".csv.gz"), "rt")))
    dkid = {(p["name"], p["team"]): str(p["dk_id"]) for p in sp}; ra = {dkid[(p["name"], p["team"])]: float(p["actual"]) for p in z["pl"] if (p["name"], p["team"]) in dkid and p["actual"] == p["actual"]}
    for sd in ("s7", "s11", "s13"):
        l = pickle.load(open(f"/home/user/lab26_{sd}/lab_{W}.pkl", "rb")); Pl = l["P"]; M0 = {i: np.asarray(l["X"][i]["f100"], float) for i in l["X"]}
        L = [tuple(c) for c in pickle.load(open(f"/home/user/lab26_{sd}/gen/lab/genlab_{W}_7_400_f100_live.pkl", "rb"))["cands"] if all(i in M0 for i in c)]
        av = np.array([sum(ra.get(i, Pl[i]["act"] or 0) for i in c) for c in L]); rng = np.random.default_rng(W * 100 + int(sd[1:]))
        arms = {"base": M0}
        for k in (1.15, 1.3): arms[f"dk{k}"] = {i: (x.mean() + k * (x - x.mean()) if Pl[i]["pos"] == "DST" else x) for i, x in M0.items()}
        for nm, M in arms.items():
            T = tot(L, M); sets = {nm: T}
            if nm == "base": sets["ctrl"] = T[rng.integers(0, T.shape[0], T.shape[0])]
            for a, TT in sets.items():
                k3 = TT.mean(0) + 3 * TT.std(0); kk = select(L, k3, 50); e = np.r_[np.repeat(kk[:3], 4), kk[3:11]]; x = av[e]
                rows.append(dict(W=W, sd=sd, arm=a, top01=int((x >= t01).sum()), top1=int((x >= t1).sum()), usd=float(money(x, fp).sum()), same3=None))
    print(W, flush=True)
D = pd.DataFrame(rows); D.to_pickle("/home/user/dd/dk1.pkl")
print(D.groupby("arm")[["top01", "top1", "usd"]].mean().round(3).to_string())
P = D.groupby(["W", "sd", "arm"]).usd.sum().unstack(); Q = D.groupby(["W", "sd", "arm"]).top1.sum().unstack()
for a in ("dk1.15", "dk1.3", "ctrl"):
    d = P[a] - P["base"]; q = Q[a] - Q["base"]; print(a, f"$ {d.mean():+.1f} (t {d.mean() / max(d.std(ddof=1), 1e-9) * np.sqrt(len(d)):.1f}) top1 {q.mean():+.3f} (t {q.mean() / max(q.std(ddof=1), 1e-9) * np.sqrt(len(q)):.1f}) up/down {(d > 0).sum()}/{(d < 0).sum()}")
