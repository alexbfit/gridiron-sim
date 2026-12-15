"""WK14SEP (T3-186): first out-of-sample live week. Separation (share of sim draws where a real lineup clears the field's 99.9th pct
of that draw's totals; mean over real top-0.1% / mean over the rest, + AUC) on the real $450K Play-Action field (contest 198601993,
178K entries), using the stored pre-lock 10k live matrix (raw sim means, run 17:06Z) with means swapped per arm:
sim = raw sim; f85 = propped players sim + .85 (props - sim) (pre-PR-41 live); f100 = props for propped players (live from wk14, PR 41);
ssm = SaberSim means (all matched players); ssq = SaberSim percentile ladders on our draw ranks (our copula); f100S = f100 + propped RBs -2.05 + 1.227 x props (T3-182 RB stretch). ALL real top-0.1% lineups vs 3 independent 30K samples of the rest (control)."""
import sys, gzip, json, re, numpy as np, pandas as pd
from scipy.stats import mannwhitneyu
Z = json.loads(gzip.decompress(open(sys.argv[1], "rb").read())); P = pd.read_csv(sys.argv[2]); F = pd.read_csv(sys.argv[3], usecols=[0, 4, 5])
F.columns = ["rank", "pts", "lu"]; F = F.dropna(subset=["lu"])
sim = {str(p): np.asarray(s, np.float32) for p, s in zip(Z["players"], Z["scores"])}
S = P[P.method == "sim"].copy(); S["id"] = S.site_player_id.astype(str); pr = P[P.method == "props"].set_index(P[P.method == "props"].site_player_id.astype(str)).m
name2id = {}
for r in S.itertuples(): name2id.setdefault(r.player_name, r.id)
pos = dict(zip(S.id, S.position))
import gzip as _gz
SS = {}
for line in _gz.open(sys.argv[4], "rt"):
    d = json.loads(line)
    if d["slate"].get("operator_name") != "Main": continue
    for g in d["projections"].values():
        for q in g["projections"]:
            if q.get("dk_points") is not None: SS[q["name"]] = q
id2name = dict(zip(S.id, S.player_name)); UQ = np.array([.001, .25, .5, .75, .85, .95, .99, .9995])
def ssl(q):
    v = [q.get(f"dk_{k}_percentile") or 0 for k in (25, 50, 75, 85, 95, 99)]; q0 = max(-4.0, v[0] - 1.5 * (v[1] - v[0])) if v[0] < 0 else 0.0
    return np.maximum.accumulate(np.array([q0] + v + [v[-1] + (v[-1] - v[-3])], float))
print("SS matched", sum(1 for i in sim if id2name.get(i) in SS), "of", len(sim))
TOK = re.compile(r"\b(QB|RB|WR|TE|FLEX|DST)\s+")
def parse(s):
    parts = TOK.split(" " + s.strip()); names = [parts[i + 1].strip() for i in range(1, len(parts) - 1, 2)]
    ids = [name2id.get(n) for n in names]; return ids if len(ids) == 9 and all(i in sim for i in ids if i) and None not in ids else None
F["ids"] = F.lu.map(parse); ok = F.ids.notna().mean(); F = F[F.ids.notna()].reset_index(drop=True); print("parsed", round(ok, 4), len(F))
pts = F.pts.values; top01 = np.sort(pts)[::-1][int(len(pts) * .001) - 1]
def arm(name):
    out = {}
    for i, x in sim.items():
        m = float(x.mean()); t = m
        if i in pr.index:
            p = float(pr[i]); t = {"sim": m, "ssm": m, "ssq": m, "f85": m + .85 * (p - m), "f100": p, "f100S": (-2.05 + 1.227 * p) if pos.get(i) == "RB" else p}[name]
        out[i] = x * (max(t, .1) / max(m, .1)) if m > 0 else x
        q = SS.get(id2name.get(i))
        if name in ("ssm", "ssq") and q is not None:
            if name == "ssm": out[i] = x * (max(float(q["dk_points"]), .1) / max(m, .1)) if m > 0 else x
            else:
                r = (np.argsort(np.argsort(x, kind="stable"), kind="stable") + .5) / len(x); out[i] = np.interp(r, UQ, ssl(q)).astype(np.float32)
    return out
rows = []
H = np.where(pts >= top01)[0]; print("top-0.1% lineups", len(H))
for smp in range(3):
    rest = np.setdiff1d(np.arange(len(F)), H); s = np.r_[H, np.random.default_rng(smp).choice(rest, 30000, replace=False)]; R = F.ids.values[s]; hit = pts[s] >= top01
    keys = sorted({i for r in R for i in r}); col = {k: j for j, k in enumerate(keys)}; J = np.array([[col[i] for i in r] for r in R])
    for a in ("sim", "f100", "ssm", "ssq"):
        M = arm(a); X = np.stack([M[k] for k in keys]); T = X[J[:, 0]].copy()
        for c in range(1, 9): T += X[J[:, c]]
        bar = np.quantile(T, .999, axis=0); p = (T >= bar[None, :]).mean(1)
        rows.append(dict(smp=smp, arm=a, nhit=int(hit.sum()), sep=p[hit].mean() / max(p[~hit].mean(), 1e-9), auc=mannwhitneyu(p[hit], p[~hit]).statistic / (hit.sum() * (~hit).sum())))
        print(rows[-1], flush=True)
D = pd.DataFrame(rows); print(D.groupby("arm")[["sep", "auc", "nhit"]].agg(["mean", "std"]).round(3).to_string())
