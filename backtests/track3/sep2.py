"""SEP2: like SEP1 but dispersion-shrink arms on each 10k seed: x -> m + k (x - m) per player (k .9/.8/.7), plus SS means x shrink.
SEP1 (Alex 12/10 mission): why does our sim barely separate the real top-0.1% Milly entries (Q156b: 1.02 vs SaberSim 1.43)?
2026 main Millys wk 3-13 (SS archive fields), 30K sampled real entries per slate. Each arm = a player x draw matrix; lineup sim p = share of
draws where it clears the field sample's own 99.9th pct. Separation = mean p(real top-0.1%) / mean p(rest); also AUC of p for the real hit.
Arms (same slates, mapped by dk_id):
  live   : stored live matrix (pool_W_7, 2k)          L10/L10b/L10c: 10k as-of live builder matrices, seeds 7/11/13 (re-draw control)
  ssmean : L10 rescaled per player to SaberSim's mean   ssmarg: L10's ranks (our copula) mapped onto SS's quantile ladder (SS marginals)
  ssind  : SS marginals, independent draws (no correlation)   ourind: L10 marginals with draws shuffled per player (no correlation)"""
import os, sys, re, gzip, json, csv, pickle, numpy as np, pandas as pd
B = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, B); sys.path.insert(0, B + "/sabersim"); import ssload  # noqa
C = B + "/cache/weekly"; RS = B + "/packed/resim"; ARMS = None
ix = [r for r in ssload.index() if "Main" in r["slate_name"] and r["date"] >= "2026-09-01"]; big = {}
for r in ix:
    if r["date"] not in big or int(r["entries"]) > int(big[r["date"]]["entries"]): big[r["date"]] = r
def rz(arm, W):
    z = json.loads(gzip.decompress(open(f"{RS}/{arm}/sim_DK-2026-{W:02d}-main.json.gz", "rb").read())); return {str(p): np.asarray(s, np.float32) for p, s in zip(z["players"], z["scores"])}
QK = np.array([0, .02, .25, .5, .75, .85, .95, .99, 1.0])
out = []
for date, r in sorted(big.items()):
    W = (pd.Timestamp(date) - pd.Timestamp("2026-09-13")).days // 7 + 1
    if not (3 <= W <= 13): continue
    sp = list(csv.DictReader(gzip.open(os.path.join(ssload.ROOT, "players", os.path.basename(r["slate_dir"]) + ".csv.gz"), "rt")))
    z = ssload.field(r); pl = z["pl"]
    # map SS player index -> dk_id via (name, team) against the players csv
    dk = {}
    for p in sp: dk.setdefault((p["name"], p["team"]), p)
    mats = {"live": {str(k): np.asarray(v, np.float32) for k, v in pickle.load(open(f"{C}/pool_{W}_7.pkl", "rb"))["matrix"].items()}}
    for a, s in (("L10", ""), ("L10b", "_s11"), ("L10c", "_s13")): mats[a] = rz(f"live10k_asof{s}_c", W)
    base = mats["L10"]; rng = np.random.default_rng(W)
    lad = {}
    for p in sp:
        try: v = [float(p[k]) for k in ("proj", "p25", "p50", "p75", "p85", "p95", "p99")]
        except ValueError: continue
        lad[str(p["dk_id"])] = v
    def qmap(u, v):   # u in (0,1) -> SS ladder
        pr, p25, p50, p75, p85, p95, p99 = v; kn = np.array([min(0, p25), max(0, p25 * .3), p25, p50, p75, p85, p95, p99, p99 * 1.25]); return np.interp(u, QK, kn)
    ssmean, ssmarg, ssind, ourind = {}, {}, {}, {}
    for i, x in base.items():
        ourind[i] = rng.permutation(x)
        if i in lad:
            ssmean[i] = x * (lad[i][0] / max(float(x.mean()), .1))
            u = (np.argsort(np.argsort(x)) + .5) / len(x); ssmarg[i] = qmap(u, lad[i]).astype(np.float32); ssind[i] = qmap(rng.random(len(x)), lad[i]).astype(np.float32)
        else: ssmean[i] = ssmarg[i] = ssind[i] = x
    mats.update(ssmean=ssmean, ssmarg=ssmarg, ssind=ssind, ourind=ourind)
    for a in ("L10", "L10b", "L10c"):
        for k in (.9, .8, .7):
            mats[f"{a}k{k}"] = {i: (x.mean() + k * (x - x.mean())).astype(np.float32) for i, x in mats[a].items()}
    ARMS = [a for a in mats if a.startswith("L10")] + ["ssmean"]
    ids = [str(dk[(p["name"], p["team"])]["dk_id"]) if (p["name"], p["team"]) in dk else None for p in pl]
    R = z["P"]; pts = np.asarray(z["pts"]); s = np.random.default_rng(W).choice(len(R), min(len(R), 30000), replace=False); R, rp = R[s], pts[s]
    top01 = np.sort(pts)[::-1][max(0, int(len(pts) * .001) - 1)]
    for a in ARMS:
        M = mats[a]; ok = np.array([all(ids[int(u)] in M for u in row) for row in R]); Ra, ra = R[ok], rp[ok]
        keys = sorted({ids[int(u)] for u in Ra.ravel()}); col = {k: j for j, k in enumerate(keys)}; nd = min(min(len(M[k]) for k in keys), int(os.environ.get("ND", 4000)))
        X = np.stack([M[k][:nd] for k in keys]); J = np.vectorize(lambda u: col[ids[int(u)]])(Ra)
        S = sum(X[J[:, c]] for c in range(9)); bar = np.quantile(S, .999, axis=0); p = (S >= bar[None, :]).mean(1); hit = ra >= top01
        from scipy.stats import mannwhitneyu
        auc = mannwhitneyu(p[hit], p[~hit]).statistic / (hit.sum() * (~hit).sum()) if hit.any() else np.nan
        out.append(dict(W=W, arm=a, n=len(ra), nhit=int(hit.sum()), kept=ok.mean(), sep=p[hit].mean() / max(p[~hit].mean(), 1e-9) if hit.any() else np.nan, auc=auc, mp=p.mean()))
        print(W, a, out[-1], flush=True)
D = pd.DataFrame(out); D.to_pickle("/home/user/sep/sep2.pkl")
print(D.groupby("arm")[["sep", "auc", "nhit", "kept"]].agg(["median", "mean"]).round(3).to_string())
