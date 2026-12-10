"""Q-cap (Alex 12/10): t3x4+8 entered 20 with at most N entries per QB (copies count), N = 20 (live), 10, 8, 4, 2; on the f100
(props 1.0 = PR 41) regenerated 2026 wk 3-13 pools, 3 sim seeds; real 2026 main Milly. Walk the k3 kept-50 order then the rest;
slot weights 4,4,4,1x8; a lineup that would push its QB over N is skipped."""
import os, sys, gzip, csv, pickle, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import tot, select  # noqa
B = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, B + "/sabersim"); import ssload  # noqa
ix = [r for r in ssload.index() if "Main" in r["slate_name"] and r["date"] >= "2026-09-01"]; big = {}
for r in ix:
    if r["date"] not in big or int(r["entries"]) > int(big[r["date"]]["entries"]): big[r["date"]] = r
wk = {(pd.Timestamp(d) - pd.Timestamp("2026-09-13")).days // 7 + 1: r for d, r in big.items()}
A_ = os.environ.get("ARM", "f100"); rows = []
def capsel(L, k3, Pl, N):
    order = list(select(L, k3, 50)); s = set(order); order += [j for j in np.argsort(-k3) if j not in s]
    W = [4, 4, 4] + [1] * 8; cnt, out = {}, []
    for j in order:
        if len(out) >= 20: break
        w = W[min(len(set(out)), 10)] if len(set(out)) < 11 else 1; w = min(w, 20 - len(out))
        q = next(i for i in L[j] if Pl[i]["pos"] == "QB")
        if cnt.get(q, 0) + w > N:
            w = N - cnt.get(q, 0)
            if w <= 0: continue
        cnt[q] = cnt.get(q, 0) + w; out += [j] * w
    return np.array(out)
for W in range(3, 14):
    r = wk[W]; z = ssload.field(r); pl = z["pl"]; fp = np.sort(z["pts"])[::-1]; N = len(fp); asc = fp[::-1]
    t01, t1 = fp[max(int(N * .001) - 1, 0)], fp[max(int(N * .01) - 1, 0)]
    sp = list(csv.DictReader(gzip.open(os.path.join(ssload.ROOT, "players", os.path.basename(r["slate_dir"]) + ".csv.gz"), "rt")))
    dkid = {(p["name"], p["team"]): str(p["dk_id"]) for p in sp}; ra = {}
    for p in pl:
        k = dkid.get((p["name"], p["team"]))
        if k and p.get("actual") is not None and p["actual"] == p["actual"]: ra[k] = float(p["actual"])
    for sd in ("s7", "s11", "s13"):
        lab = pickle.load(open(f"/home/user/lab26_{sd}/lab_{W}.pkl", "rb")); Pl = lab["P"]
        L = pickle.load(open(f"/home/user/lab26_{sd}/gen/lab/genlab_{W}_7_400_{A_}_live.pkl", "rb"))["cands"]
        T = tot(L, {i: lab["X"][i][A_] for i in lab["X"]}); k3 = T.mean(0) + 3 * T.std(0)
        av = np.array([sum(ra.get(i, Pl[i]["act"] or 0) for i in c) for c in L])
        for cap in (20, 10, 8, 4, 2):
            e = av[capsel(L, k3, Pl, cap)]; rk = N - np.searchsorted(asc, e, side="right") + 1
            rows.append(dict(W=W, seed=sd, cap=cap, n=len(e), top01=int((e >= t01).sum()), top1=int((e >= t1).sum()), best=int(rk.min()), pct=float(1 - rk.mean() / N), nqb=len({next(i for i in L[j] if Pl[i]["pos"] == "QB") for j in capsel(L, k3, Pl, cap)})))
D = pd.DataFrame(rows); D.to_pickle("/home/user/sep/qcap.pkl")
print(D.groupby("cap")[["n", "nqb", "top01", "top1", "pct"]].mean().round(3).to_string())
print("median best rank", D.groupby("cap").best.median().to_dict(), "| weeks with any top-0.1%", D[D.top01 > 0].groupby("cap").W.nunique().to_dict())
X = D.groupby(["W", "cap"])[["top01", "top1", "pct"]].mean().unstack()
for c in (10, 8, 4, 2):
    for m in ("top01", "top1", "pct"):
        d = X[m][c] - X[m][20]; print(f"cap{c}-live {m}: {d.mean():+.3f} (t {d.mean() / max(d.std(ddof=1), 1e-9) * np.sqrt(len(d)):.1f}, wks up {int((d > 0).sum())} down {int((d < 0).sum())})")
print(D.pivot_table(index="W", columns="cap", values="top01", aggfunc="sum").to_string())
