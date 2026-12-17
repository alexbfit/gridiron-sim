"""TC1 (gap #4, 12/17): where do the sim's top-end odds run high? 2026 wk 3-13 real Millys, lab26 f100 10k matrices x 3 sims.
For each lineup: predicted P(total >= real top-0.1% bar) and P(>= top-1% bar) from the sim draws vs actual hit.
Groups: random real field lineups (no selection), our 400 pool, kept-50, entered t3x4+8 (unique lineups x copies).
Ratio pred/obs per group. Field ~ calibration of the joint law; entered vs pool ~ selection (winner's curse)."""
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
    z = ssload.field(r); fp = np.sort(z["pts"]); N = len(fp); t01, t1 = fp[::-1][int(N * .001) - 1], fp[::-1][int(N * .01) - 1]
    sp = list(csv.DictReader(gzip.open(os.path.join(ssload.ROOT, "players", os.path.basename(r["slate_dir"]) + ".csv.gz"), "rt")))
    dk = {(p["name"], p["team"]): str(p["dk_id"]) for p in sp}; ids = [dk.get((p["name"], p["team"])) for p in z["pl"]]
    ra = {ids[k]: float(p["actual"]) for k, p in enumerate(z["pl"]) if ids[k] and p["actual"] == p["actual"]}
    rng = np.random.default_rng(W); s = rng.choice(len(z["P"]), 20000, replace=False)
    for sd in ("s7", "s11", "s13"):
        l = pickle.load(open(f"/home/user/lab26_{sd}/lab_{W}.pkl", "rb")); M = {i: np.asarray(l["X"][i]["f100"], np.float32) for i in l["X"]}
        Fd = [tuple(ids[int(u)] for u in z["P"][k]) for k in s]; Fd = [c for c in Fd if all(i in M for i in c)]
        L = [tuple(c) for c in pickle.load(open(f"/home/user/lab26_{sd}/gen/lab/genlab_{W}_7_400_f100_live.pkl", "rb"))["cands"] if all(i in M for i in c)]
        T = tot(L, M); k3 = T.mean(0) + 3 * T.std(0); kk = select(L, k3, 50); ent = list(np.r_[np.repeat(kk[:3], 4), kk[3:11]])
        def go(grp, Ls, TT=None, w=None):
            TT = tot(Ls, M) if TT is None else TT; a = np.array([sum(ra.get(i, 0) for i in c) for c in Ls]); w = np.ones(len(Ls)) if w is None else w
            for bar, nm in ((t01, "01"), (t1, "1")):
                p = (TT >= bar).mean(0); rows.append(dict(W=W, sd=sd, grp=grp, bar=nm, n=w.sum(), pred=float((p * w).sum()), obs=float(((a >= bar) * w).sum())))
        for c0 in range(0, len(Fd), 5000): go("field", Fd[c0:c0 + 5000])
        go("pool", L, T); go("kept50", [L[j] for j in kk], T[:, kk]); go("entered", [L[j] for j in ent], T[:, ent])
    print(W, flush=True)
D = pd.DataFrame(rows); D.to_pickle("/home/user/dd/tc1.pkl")
G = D.groupby(["bar", "grp"])[["n", "pred", "obs"]].sum(); G["pred_rate"] = G.pred / G.n; G["obs_rate"] = G.obs / G.n; G["ratio"] = G.pred / G.obs
print(G.round(4).to_string())
