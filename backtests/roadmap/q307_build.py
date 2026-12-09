"""Q307 build: T3-75-style labs for non-main classic slates (Early Only, Afternoon Only 4:05) from the lb archive + SaberSim player files.
Actuals solved by least squares from the downloaded boards' lineups (pids -> players), as ssload does from Millys. Draws: SaberSim quantile
ladders on T3-75's Gaussian copula (t375_build cor()), 2,000 draws, means ss (avg = ss; no props). Writes /home/user/labx/lab_<cid>.pkl
(cid = the slate's biggest downloaded board). argv: kinds (default 'Early Only,Afternoon Only')."""
import os, sys, gzip, csv, json, pickle, numpy as np, pandas as pd
from scipy import stats
from multiprocessing import Pool
from _t375cor import cor
LB = "/home/user/lb"; PD = "/home/user/gridiron-sim/backtests/fields/sabersim/nfl/players"; OUT = "/home/user/labx"; os.makedirs(OUT, exist_ok=True)
U = np.array([.001, .25, .5, .75, .85, .95, .99, .9995]); ORDER = ["QB", "RB", "RB", "WR", "WR", "WR", "TE", "FLEX", "DST"]
KINDS = (sys.argv[1] if len(sys.argv) > 1 else "Early Only,Afternoon Only").split(",")
def fl(x):
    try: return float(x)
    except ValueError: return np.nan
def qf(p):
    q = [p["p25"], p["p50"], p["p75"], p["p85"], p["p95"], p["p99"]]; lo = (-4.0 if p["pos"] == "DST" else 0.0); q0 = max(lo, q[0] - 1.5 * (q[1] - q[0]))
    y = np.maximum.accumulate(np.array([q0] + q + [q[-1] + (q[-1] - q[-3])])); return lambda u: np.interp(u, U, y)
def build(item):
    sid, g = item; g = g.sort_values("entries", ascending=False); cid = g.contest_id.iloc[0]; fn = f"{OUT}/lab_{cid}.pkl"
    if os.path.exists(fn): return fn
    sd = os.path.basename(g.slate_dir.iloc[0]); pf = f"{PD}/{sd}.csv.gz"
    if not os.path.exists(pf): return None
    pl = [dict(pid=r["pid"], name=r["name"], team=r["team"], opp=r["opp"], pos=r["pos"], sal=int(r["salary"] or 0), **{k: fl(r[k]) for k in ("proj", "p25", "p50", "p75", "p85", "p95", "p99", "actual", "proj_own_mme")}) for r in csv.DictReader(gzip.open(pf, "rt"))]
    ix = {p["pid"]: i for i, p in enumerate(pl)}; Ls, pts = [], []
    for c in g.contest_id:
        f = f"{LB}/leaderboards/nfl/contest_{c}.json.gz"
        if not os.path.exists(f): continue
        for l in json.load(gzip.open(f))["lineups"]:
            if len(l.get("pids") or []) == 9 and all(p in ix for p in l["pids"]) and l["points"] is not None: Ls.append([ix[p] for p in l["pids"]]); pts.append(float(l["points"]))
    if len(Ls) < 200: return None
    Ls = np.array(Ls); pts = np.array(pts)
    for i, p in enumerate(pl):
        if not p["pos"]:
            sl = [ORDER[c] for c in range(9) if c != 7 and (Ls[:, c] == i).any()]
            if sl: p["pos"] = max(set(sl), key=sl.count)
    rng = np.random.default_rng(int(cid) % 2**31); rows = rng.choice(len(Ls), min(len(Ls), 40000), replace=False); Uq = np.unique(Ls); col = {u: k for k, u in enumerate(Uq)}
    M = np.zeros((len(rows), len(Uq)))
    for c in range(9): np.add.at(M, (np.arange(len(rows)), [col[u] for u in Ls[rows, c]]), 1)
    sol = np.linalg.lstsq(M, pts[rows], rcond=None)[0]; solved = {u: float(v) for u, v in zip(Uq, sol)}
    fit = float(np.abs(np.array([sum(solved[u] for u in l) for l in Ls[rows[:2000]]]) - pts[rows[:2000]]).max())
    keep = [i for i, p in enumerate(pl) if p["pos"] in ("QB", "RB", "WR", "TE", "DST") and p["sal"] > 0 and p["proj"] == p["proj"] and p["proj"] > 0.3 and p["p99"] == p["p99"]]
    for i in keep:
        p = pl[i]; p["rk"] = sum(1 for j in keep if pl[j]["team"] == p["team"] and pl[j]["pos"] == p["pos"] and pl[j]["proj"] > p["proj"]); p["game"] = "_".join(sorted([p["team"], p["opp"]]))
    n = len(keep); R = np.eye(n)
    for a in range(n):
        for b in range(a + 1, n):
            if pl[keep[a]]["game"] == pl[keep[b]]["game"]: R[a, b] = R[b, a] = cor(pl[keep[a]], pl[keep[b]])
    w, V = np.linalg.eigh(R); R = V @ np.diag(np.clip(w, 1e-3, None)) @ V.T; dd = np.sqrt(np.diag(R)); R = R / dd[:, None] / dd[None, :]
    Zs = stats.norm.cdf(rng.standard_normal((2000, n)) @ np.linalg.cholesky(R).T); X, P = {}, {}
    for k, i in enumerate(keep):
        p = pl[i]; x = qf(p)(Zs[:, k]).astype(np.float32); mu = max(float(x.mean()), .1); xs = (x * (p["proj"] / mu)).astype(np.float32)
        X[i] = {"ss": xs, "avg": xs, "props": xs}
        a = solved.get(i, p["actual"] if p["actual"] == p["actual"] else 0.0)
        P[i] = dict(name=p["name"], pos=p["pos"], team=p["team"], opp=p["opp"], salary=float(p["sal"]), game=p["game"], act=a, act_fix=a, proj=p["proj"], props_mean=p["proj"], has_props=False, own=p["proj_own_mme"], status="")
    sp = np.sort(pts)[::-1]
    lab = dict(date=str(g.date.iloc[0]), cid=cid, slate_id=sid, kind=g.slate_name.iloc[0], entries=len(sp), pts=sp, first=float(sp[0]), top1=float(sp[max(0, int(len(sp) * .01) - 1)]), top01=float(sp[max(0, int(len(sp) * .001) - 1)]), P=P, X=X, fit_err=fit)
    pickle.dump(lab, open(fn, "wb")); return fn
if __name__ == "__main__":
    d = pd.read_csv(f"{LB}/contests_index.csv", dtype={"contest_id": str})
    have = {f.split("_")[1].split(".")[0] for f in os.listdir(f"{LB}/leaderboards/nfl") if f.endswith(".json.gz")}
    d = d[(d.game_type == "Classic") & d.contest_id.isin(have) & d.slate_name.str.contains("|".join(KINDS)) & ~d.date.str[5:7].isin(["01", "02"])]
    items = list(d.groupby("slate_id"))
    with Pool(4) as p:
        for r in p.imap_unordered(build, items): print(r, flush=True)
