"""Load the SaberSim NFL archive (backtests/fields/sabersim/nfl): Millionaire fields + slate players, parsed into arrays.
field(contest_id) -> dict(pts, rank, P (n x 9 player index, slot order QB RB RB WR WR WR TE FLEX DST), players list)."""
import os, csv, gzip, re, pickle
import numpy as np
ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "fields", "sabersim", "nfl")
CACHE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "cache", "sabersim"); os.makedirs(CACHE, exist_ok=True)
SLOT = re.compile(r"\b(DST|FLEX|QB|RB|TE|WR) ")
ORDER = ["QB", "RB", "RB", "WR", "WR", "WR", "TE", "FLEX", "DST"]
def index():
    return list(csv.DictReader(open(os.path.join(ROOT, "millionaire_index.csv"))))
def f(x):
    try: return float(x)
    except ValueError: return np.nan
def players(slate_dir):
    rows = list(csv.DictReader(gzip.open(os.path.join(ROOT, "players", os.path.basename(slate_dir) + ".csv.gz"), "rt")))
    out = []
    for r in rows:
        d = dict(name=r["name"], team=r["team"], opp=r["opp"], pos=r["pos"], sal=int(r["salary"] or 0), gid=r["gid"])
        for k in ("proj", "proj_std", "p25", "p50", "p75", "p85", "p95", "p99", "actual", "proj_own_mme", "proj_own_se", "actual_own_milly"): d[k] = f(r[k])
        out.append(d)
    return out
def anchor(z):
    """T3-191b fix (12/16): the lineup-total solve can't identify a constant split between QB (1 per lineup), DST (1) and the 7 RB/WR/TE
    slots: any shift a (QB) + b (DST) + 7c (skill) = 0 leaves every lineup total unchanged, and lstsq's min-norm pick put QBs ~5-7 low
    and DSTs ~3-5 high. Re-anchor with the median gap to SaberSim's own player FPTS (ss_actual) for QB and skill players, b = -(a + 7c).
    Lineup totals are unchanged. Idempotent (flag 'anchored')."""
    if z.get("anchored"): return z
    pl = z["pl"]; used = set(np.unique(z["P"]).tolist())
    def gap(ok): v = [p["ss_actual"] - p["actual"] for i, p in enumerate(pl) if i in used and ok(p) and not np.isnan(p.get("ss_actual", np.nan)) and not np.isnan(p["actual"])]; return float(np.median(v)) if len(v) >= 5 else 0.0
    a = gap(lambda p: p["pos"] == "QB"); c = gap(lambda p: p["pos"] in ("RB", "WR", "TE")); b = -(a + 7 * c)
    for i, p in enumerate(pl):
        if i in used and not np.isnan(p["actual"]): p["actual"] = round(p["actual"] + {"QB": a, "DST": b}.get(p["pos"], c if p["pos"] in ("RB", "WR", "TE") else 0.0), 2)
    z["anchored"] = (a, b, c); return z
def field(row):
    fn = os.path.join(CACHE, f"field_{row['contest_id']}.pkl")
    if os.path.exists(fn): return anchor(pickle.load(open(fn, "rb")))
    pl = players(row["slate_dir"]); byname = {}
    for i, p in enumerate(pl):
        if p["name"] not in byname or (np.isnan(pl[byname[p["name"]]]["proj"]) and not np.isnan(p["proj"])): byname[p["name"]] = i
    pts, P, bad, side = [], [], 0, {}
    for r in csv.reader(gzip.open(os.path.join(ROOT, "fields", row["file"]), "rt")):
        if r[0] == "Rank": continue
        if len(r) > 10 and r[7]:
            side[r[7].strip()] = (f(r[10]) if r[10] else np.nan, f(r[9].rstrip("%")) if r[9] else np.nan)
        if not r[5]: continue
        toks = SLOT.split(" " + r[5].strip() + " ")[1:]; sl = {}
        for k in range(0, len(toks) - 1, 2): sl.setdefault(toks[k], []).append(toks[k + 1].strip())
        try: idx = [byname[sl[s].pop(0)] for s in ORDER]
        except (KeyError, IndexError): bad += 1; continue
        P.append(idx); pts.append(float(r[4]))
    for nm, (fp, dr) in side.items():
        if nm in byname:
            p = pl[byname[nm]]; p["drafted"] = dr
            if not np.isnan(fp): p["actual"] = fp
    z = dict(pts=np.array(pts, np.float32), P=np.array(P, np.int32), pl=pl, bad=bad, entries=int(row["entries"]))
    a = np.array([p["actual"] for p in pl], np.float64); U = np.unique(z["P"])  # solve every rostered player from the lineup totals (SS FPTS miss bonuses / some players)
    if len(U):
        rows = np.random.default_rng(0).choice(len(z["pts"]), min(len(z["pts"]), 40000), replace=False); Pr = z["P"][rows]
        res = z["pts"][rows].astype(np.float64); col = {u: k for k, u in enumerate(U)}
        M = np.zeros((len(rows), len(U)))
        for c in range(9):
            m = np.isin(Pr[:, c], U); np.add.at(M, (np.where(m)[0], [col[u] for u in Pr[m, c]]), 1)
        sol = np.linalg.lstsq(M, res, rcond=None)[0]
        for u, v in zip(U, sol): pl[u]["ss_actual"] = pl[u]["actual"]; pl[u]["actual"] = round(float(v), 2)
        a = np.array([p["actual"] for p in pl], np.float64)
    z["fit_err"] = float(np.nanmax(np.abs(a[z["P"]].sum(1) - z["pts"])))
    o = np.argsort(-z["pts"], kind="stable"); z["pts"], z["P"] = z["pts"][o], z["P"][o]
    pickle.dump(z, open(fn, "wb")); return anchor(z)
