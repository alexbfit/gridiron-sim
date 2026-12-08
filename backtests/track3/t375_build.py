"""T3-75 build: a classic replay lab on the SaberSim Millionaire fields (biggest Milly per Sunday main, 2024-26). Per slate:
players with an SS projection (QB/RB/WR/TE/DST, salary > 0), actual DK points solved by ssload from lineup totals, 2,000
draws: each player's marginal = SaberSim's own quantile ladder (p25..p99, tails extended) on a Gaussian copula with the R76
role correlations within a game (t330_build.cor, plus DST rules). Three mean versions on the same draws (rescaled):
ss (SaberSim proj), props (7am props-implied from synthv, SS where missing; 2024-25 only), avg (50/50).
Writes cache/sabersim/lab_<cid>.pkl. argv: years (default 2024 2025)."""
import os, sys, pickle, datetime, re, unicodedata
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "sabersim"))
from t3lib import C as WC, np  # noqa
import ssload
from scipy import stats
OUT = ssload.CACHE
def nk(s): s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower(); s = re.sub(r"\b(jr|sr|ii|iii|iv)\b|[^a-z ]", "", s); return " ".join(s.split())
def cor(a, b):
    pa, pb = sorted([a["pos"], b["pos"]])
    if "DST" in (pa, pb):
        d, o = (a, b) if a["pos"] == "DST" else (b, a)
        if o["pos"] == "DST": return -.05
        if o["team"] == d["team"]: return .10 if o["pos"] == "RB" else -.02
        return -.35 if o["pos"] == "QB" else -.15
    if a["team"] == b["team"]:
        if {a["pos"], b["pos"]} == {"QB", "WR"}: return .39 if min(a["rk"], b["rk"]) == 0 else .34
        return {("QB", "TE"): .27, ("QB", "RB"): .06, ("RB", "WR"): .03, ("WR", "WR"): .02, ("TE", "WR"): .02, ("RB", "TE"): .03}.get((pa, pb), .0)
    if pa == pb == "QB": return .15
    if "QB" in (pa, pb) and ({pa, pb} & {"WR", "TE"}): return .09
    if (pa, pb) == ("RB", "WR"): return .05
    if pa == pb == "RB": return -.13
    return .03
U = np.array([.001, .25, .5, .75, .85, .95, .99, .9995])
def qf(p):
    q = [p["p25"], p["p50"], p["p75"], p["p85"], p["p95"], p["p99"]]; lo = (-4.0 if p["pos"] == "DST" else 0.0); q0 = max(lo, q[0] - 1.5 * (q[1] - q[0]))
    y = np.maximum.accumulate(np.array([q0] + q + [q[-1] + (q[-1] - q[-3])]))
    return lambda u: np.interp(u, U, y)
YEARS = [int(a) for a in sys.argv[1:]] or [2024, 2025]
ix = [r for r in ssload.index() if "Main" in r["slate_dir"] and int(r["date"][:4]) in YEARS and r["date"][5:7] not in ("01", "02")]
big = {}
for r in ix:
    if r["date"] not in big or int(r["entries"]) > int(big[r["date"]]["entries"]): big[r["date"]] = r
props = {}
for yr, d1 in ((2024, datetime.date(2024, 9, 8)), (2025, datetime.date(2025, 9, 7))):
    if yr not in YEARS: continue
    for wk, d in pickle.load(open(f"{WC}/synthv_{yr}.pkl", "rb")).items():
        props[str(d1 + datetime.timedelta(days=7 * (wk - 1)))] = {(nk(p["name"]), p["team"]): p["proj"] for p in d["P"].values()}
for date, row in sorted(big.items()):
    fn = f"{OUT}/lab_{row['contest_id']}.pkl"
    if os.path.exists(fn): continue
    z = ssload.field(row); pl = z["pl"]
    if any(not p["pos"] for p in pl):   # some slate files carry no positions: infer from the lineup slots (FLEX ignored)
        import collections
        slots = collections.defaultdict(collections.Counter)
        for c, lbl in enumerate(ssload.ORDER):
            if lbl == "FLEX": continue
            for u, k in zip(*np.unique(z["P"][:, c], return_counts=True)): slots[u][lbl] += k
        for u, cnt in slots.items():
            if not pl[u]["pos"]: pl[u]["pos"] = cnt.most_common(1)[0][0]
    rng = np.random.default_rng(int(row["contest_id"]) % 2**31)
    keep = [i for i, p in enumerate(pl) if p["pos"] in ("QB", "RB", "WR", "TE", "DST") and p["sal"] > 0 and not np.isnan(p["proj"]) and p["proj"] > 0.3 and not np.isnan(p["p99"])]
    for i in keep:
        p = pl[i]; p["rk"] = sum(1 for j in keep if pl[j]["team"] == p["team"] and pl[j]["pos"] == p["pos"] and pl[j]["proj"] > p["proj"])
        p["game"] = "_".join(sorted([p["team"], p["opp"]]))
    n = len(keep); R = np.eye(n)
    for a in range(n):
        for b in range(a + 1, n):
            pa, pb = pl[keep[a]], pl[keep[b]]
            if pa["game"] == pb["game"]: R[a, b] = R[b, a] = cor(pa, pb)
    w, V = np.linalg.eigh(R); R = V @ np.diag(np.clip(w, 1e-3, None)) @ V.T; dd = np.sqrt(np.diag(R)); R = R / dd[:, None] / dd[None, :]
    Zs = stats.norm.cdf(rng.standard_normal((2000, n)) @ np.linalg.cholesky(R).T)
    pm = props.get(date, {}); X = {}; P = {}
    for k, i in enumerate(keep):
        p = pl[i]; x = qf(p)(Zs[:, k]).astype(np.float32); mu = max(float(x.mean()), .1)
        pp = pm.get((nk(p["name"]), p["team"])) if p["pos"] != "DST" else None
        means = {"ss": p["proj"], "props": pp if pp else p["proj"]}; means["avg"] = (means["ss"] + means["props"]) / 2
        X[i] = {m: (x * (v / mu)).astype(np.float32) for m, v in means.items()}
        P[i] = dict(name=p["name"], pos=p["pos"], team=p["team"], opp=p["opp"], salary=float(p["sal"]), game=p["game"], act=float(p["actual"]) if not np.isnan(p["actual"]) else 0.0,
                    proj=means["ss"], props_mean=means["props"], has_props=pp is not None, own=p["proj_own_mme"], status="")
    lab = dict(date=date, cid=row["contest_id"], entries=int(row["entries"]), pts=z["pts"], first=float(z["pts"][0]), P=P, X=X,
               top01=float(z["pts"][max(0, int(len(z["pts"]) * .001) - 1)]), top1=float(z["pts"][max(0, int(len(z["pts"]) * .01) - 1)]))
    pickle.dump(lab, open(fn, "wb")); print(date, row["contest_id"], row["entries"], "players", n, "with props", sum(P[i]["has_props"] for i in P), "fit_err", round(z["fit_err"], 2), flush=True)
