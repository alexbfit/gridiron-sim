"""SEP6: QB-own-RB correlation fix on the PR-41 base. Live box sim QB-RB ~+.24 vs real +.06 (pbp lab, 700 team-games).
RB z -> z - b * z(QB), re-ranked onto the RB's own draws (marginals kept). b .1/.2/.3. Prints the mean QB-RB corr per arm.
SEP5: on the PR-41 base (props only for propped players), scale the NO-props players' means (sim x ext-missing discount) by k.
SEP4: props-weight arms. Stored wk 3-13 as-of matrices carry the OLD .55 props blend; live is .85 since 12/9 (PR 17).
For propped players mean -> bl + f (props - bl): pf0.67 ~ the current live .85 blend, pf1 = props only. ssm_p = SaberSim reference.
SEP3 (Alex 12/10 mission, after SEP1/SEP2): where does SaberSim's ~+.10 separation edge come from, and can our copula beat it?
Same frame as SEP1 (2026 main Millys wk 3-13, 30K real entries, p = share of draws clearing the field's 99.9th pct), every arm on all
three 10k as-of seeds (s7/s11/s13) and averaged. Arms:
  base               : the as-of 10k builder matrix
  ssm / ssm_<POS>    : rescale player means to SaberSim's (all, or one position only) -> which positions carry SS's edge
  ssm_np / ssm_p     : SS means only for players with / without our props mean (pool 'props' empty -> no-props)
  tm<l> / gm<l>      : copula boost, marginals kept: z' ~ z + l * mean z of the player's team (tm) or game (gm) per draw
SEP2 (dispersion shrink) was neutral to negative, so not repeated."""
import os, sys, gzip, json, csv, pickle, numpy as np, pandas as pd
from multiprocessing import Pool
from scipy.stats import norm, mannwhitneyu
B = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, B + "/sabersim"); import ssload  # noqa
C = B + "/cache/weekly"; RS = B + "/packed/resim"; ND = int(os.environ.get("ND", 4000)); OUT = os.environ.get("OUT", "/home/user/sep/sep6.pkl")
SEEDS = (("s7", ""), ("s11", "_s11"), ("s13", "_s13"))
ix = [r for r in ssload.index() if "Main" in r["slate_name"] and r["date"] >= "2026-09-01"]; big = {}
for r in ix:
    if r["date"] not in big or int(r["entries"]) > int(big[r["date"]]["entries"]): big[r["date"]] = r

def rz(arm, W):
    z = json.loads(gzip.decompress(open(f"{RS}/{arm}/sim_DK-2026-{W:02d}-main.json.gz", "rb").read())); return {str(p): np.asarray(s, np.float32)[:ND] for p, s in zip(z["players"], z["scores"])}

def boost(M, grp, lam):
    ks = [k for k in M if k in grp]; Z = {}
    for k in ks:
        r = np.argsort(np.argsort(M[k], kind="stable"), kind="stable"); Z[k] = norm.ppf((r + .5) / len(r))
    F = {}
    for k in ks: F.setdefault(grp[k], []).append(Z[k])
    F = {g: np.mean(v, 0) for g, v in F.items()}; out = dict(M)
    for k in ks:
        z2 = Z[k] + lam * F[grp[k]]; srt = np.sort(M[k]); out[k] = srt[np.argsort(np.argsort(z2, kind="stable"), kind="stable")].astype(np.float32)
    return out

def score(M, R, ids, rp, top01):
    ok = np.array([all(ids[int(u)] in M for u in row) for row in R]); Ra, ra = R[ok], rp[ok]
    keys = sorted({ids[int(u)] for u in Ra.ravel()}); col = {k: j for j, k in enumerate(keys)}
    X = np.stack([M[k] for k in keys]); J = np.vectorize(lambda u: col[ids[int(u)]])(Ra)
    S = X[J[:, 0]].copy()
    for c in range(1, 9): S += X[J[:, c]]
    bar = np.quantile(S, .999, axis=0); p = (S >= bar[None, :]).mean(1); hit = ra >= top01
    auc = mannwhitneyu(p[hit], p[~hit]).statistic / (hit.sum() * (~hit).sum())
    return dict(sep=p[hit].mean() / max(p[~hit].mean(), 1e-9), auc=auc, nhit=int(hit.sum()), kept=ok.mean())

def week(arg):
    date, r = arg; W = (pd.Timestamp(date) - pd.Timestamp("2026-09-13")).days // 7 + 1
    sp = list(csv.DictReader(gzip.open(os.path.join(ssload.ROOT, "players", os.path.basename(r["slate_dir"]) + ".csv.gz"), "rt")))
    z = ssload.field(r); pl = z["pl"]; dk = {}
    for p in sp: dk.setdefault((p["name"], p["team"]), p)
    ssm = {}
    for p in sp:
        try: ssm[str(p["dk_id"])] = (float(p["proj"]), p["pos"])
        except ValueError: pass
    pool = pickle.load(open(f"{C}/pool_{W}_7.pkl", "rb"))["players"]
    team = {str(k): v["team"] for k, v in pool.items()}; game = {str(k): v["game"] for k, v in pool.items()}
    hasp = {str(k) for k, v in pool.items() if v.get("props") not in (None, "", 0) and v.get("props") == v.get("props")}
    prm = {str(k): float(v["props"]) for k, v in pool.items() if str(k) in hasp}; pos_ = {str(k): v["pos"] for k, v in pool.items()}
    ids = [str(dk[(p["name"], p["team"])]["dk_id"]) if (p["name"], p["team"]) in dk else None for p in pl]
    R = z["P"]; pts = np.asarray(z["pts"]); s = np.random.default_rng(W).choice(len(R), min(len(R), 30000), replace=False); R, rp = R[s], pts[s]
    top01 = np.sort(pts)[::-1][max(0, int(len(pts) * .001) - 1)]; out = []
    for sd, suf in SEEDS:
        base = rz(f"live10k_asof{suf}_c", W)
        def ssmx(f): return {i: (x * (ssm[i][0] / max(float(x.mean()), .1)) if i in ssm and f(i) else x) for i, x in base.items()}
        b1 = {i: (x * (prm[i] / max(float(x.mean()), .1)) if i in prm else x) for i, x in base.items()}
        arms = {"pf1": b1}
        qbt = {}
        for i in b1:
            if pos_.get(i) == "QB" and (team.get(i) not in qbt or float(b1[i].mean()) > float(b1[qbt[team[i]]].mean())): qbt[team[i]] = i
        def fix(bb):
            out = dict(b1); cs = []
            for i, x in b1.items():
                if pos_.get(i) != "RB" or team.get(i) not in qbt or float(x.mean()) < 3: continue
                q = b1[qbt[team[i]]]; zr = norm.ppf((np.argsort(np.argsort(x, kind="stable"), kind="stable") + .5) / len(x)); zq = norm.ppf((np.argsort(np.argsort(q, kind="stable"), kind="stable") + .5) / len(q))
                z2 = zr - bb * zq; out[i] = np.sort(x)[np.argsort(np.argsort(z2, kind="stable"), kind="stable")].astype(np.float32); cs.append((np.corrcoef(x, q)[0, 1], np.corrcoef(out[i], q)[0, 1]))
            print(W, sd, "b", bb, "QB-RB corr %.3f -> %.3f" % tuple(np.mean(cs, 0)), flush=True); return out
        for bb in (.1, .2, .3): arms[f"qbrb{bb}"] = fix(bb)
        for a, M in arms.items():
            out.append(dict(W=W, seed=sd, arm=a, **score(M, R, ids, rp, top01))); print(W, sd, a, {k: round(float(v), 3) for k, v in out[-1].items() if k in ("sep", "auc")}, flush=True)
    return out

if __name__ == "__main__":
    jobs = [(d, r) for d, r in sorted(big.items()) if 3 <= (pd.Timestamp(d) - pd.Timestamp("2026-09-13")).days // 7 + 1 <= 13]
    with Pool(int(os.environ.get("NP", 3))) as pool: res = pool.map(week, jobs, chunksize=1)
    D = pd.DataFrame([x for r in res for x in r]); D.to_pickle(OUT)
    G = D.groupby(["W", "arm"])[["sep", "auc"]].mean().reset_index(); P = G.pivot(index="W", columns="arm", values="sep"); A = G.pivot(index="W", columns="arm", values="auc")
    for c in P.columns:
        d = P[c] - P["pf1"]; da = A[c] - A["pf1"]
        print(f"{c:8s} sep {P[c].mean():.3f} auc {A[c].mean():.3f} | vs base sep {d.mean():+.3f} (t {d.mean() / max(d.std(ddof=1), 1e-9) * np.sqrt(len(d)):.1f}) auc {da.mean():+.4f} (t {da.mean() / max(da.std(ddof=1), 1e-9) * np.sqrt(len(da)):.1f})")
