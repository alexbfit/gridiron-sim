"""Round 151 (argv mode ours|blend|ss): R150 with the sim draws rescaled per player to our mean, the 50/50 blend with SaberSim's mean, or SaberSim's mean (projections in ranking follow the same). Round 150: Showdown rules graded on 19 REAL 2024 Showdown fields (SaberSim archive, 11 games, 1.2K-12K entries), with real DK
salaries and real field scores/payouts. Our player pool, projections and sim draws come from props_synthk2_2024 (same game).
Arms: 150-sets (near97, cap 0.5/1/2/5 on modelled copies, w0.5, w0.5 + cap1), 20-sets (near97, cap1, cap5), 3-sets (top3, top3 cap1,
script3, script3 cap1), 1 (top1, top1 cap1). Metrics: best rank, picks in top 1%, any solo top-3, prize / fees (tie-split)."""
import os, sys, csv, collections
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "showdown"))
import numpy as np, pickle
import replay
from select_lab import pick
from near28 import near_multi
from r88 import wnear
import sdload
def script3(X, L, z, pl, mask=None):
    tm = sorted({p["team"] for p in pl}); off = lambda t: X[:, [i for i, p in enumerate(pl) if p["team"] == t and p["pos"] in ("QB", "RB", "WR", "TE")]].sum(1)
    mg = off(tm[0]) - off(tm[1]); q = np.quantile(mg, [1 / 3, 2 / 3]); out = []
    for m in (mg <= q[0], (mg > q[0]) & (mg <= q[1]), mg > q[1]):
        n2, _ = near_multi(X[m], L, fracs=(.97,)); o2 = np.lexsort((-z["mean"], -n2[.97].astype(float)))
        out.append(next(int(j) for j in o2 if int(j) not in out and (mask is None or mask[j])))
    return out
def pick1cpt(order, z, n):
    out, six = [], set()
    for j in order:
        s6 = frozenset(z["L"][j].tolist())
        if s6 in six: continue
        six.add(s6); out.append(int(j))
        if len(out) == n: break
    return out
def cpt3(order, z):
    out, seen = [], set()
    for j in order:
        c = int(z["L"][j, 0])
        if c not in seen: seen.add(c); out.append(int(j))
        if len(out) == 3: break
    return out
def script3t(X, L, z, pl):
    tot = X[:, [i for i, p in enumerate(pl) if p["pos"] in ("QB", "RB", "WR", "TE")]].sum(1); q = np.quantile(tot, [1 / 3, 2 / 3]); out = []
    for m in (tot <= q[0], (tot > q[0]) & (tot <= q[1]), tot > q[1]):
        n2, _ = near_multi(X[m], L, fracs=(.97,)); o2 = np.lexsort((-z["mean"], -n2[.97].astype(float)))
        out.append(next(int(j) for j in o2 if int(j) not in out))
    return out
def quota(order, z, n, m, k, min_uniq=1):
    a = pick(order, z, None, k, min_uniq=min_uniq, mask=m); rest = [int(j) for j in pick(order, z, None, n + k, min_uniq=min_uniq) if int(j) not in set(a)]
    return list(a) + rest[:n - len(a)]
FEE = {r["contest_id"]: float(r["entry_fee"]) for r in csv.DictReader(open(os.path.join(sdload.ROOT, "contests_index.csv")))}
G = pickle.load(open(os.path.join(paths.cache("showdown"), "props_synthk2_2024.pkl"), "rb"))
MODE = sys.argv[1]
if MODE == "blendgf": MODE = "blend+gf"
Z = [z for z in sdload.load() if z.get("g")]; cachez = {}; res = collections.defaultdict(list)
for z in Z:
    v = G[z["g"]]; ss = z["ss"]
    pidlast = {}
    for i, r in enumerate(ss): pidlast[r["pid"]] = i
    pl, act = [], []; keepk = [k for k in range(len(v["pl"])) if k in z["map"]]
    for k in keepk:
        p = v["pl"][k]
        nm = ss[z["map"][k]]["name"]; rows = [i for i, r in enumerate(ss) if r["name"] == nm and r["team"] == ss[z["map"][k]]["team"]]
        sal = min(int(ss[i]["salary"]) for i in rows); ids = {pidlast[ss[i]["pid"]] for i in rows}
        a = next((z["act_ss"][i] for i in ids if i in z["act_ss"]), p["act"]); act.append(a)
        sp = [float(ss[i]["proj"]) for i in rows if ss[i]["proj"]]; sp = min(sp) if sp else p["proj"]
        tgt = {"ours": p["proj"], "blend": 0.5 * (p["proj"] + sp), "ss": sp}[next((t for t in MODE.split("+") if t in ("ours", "blend", "ss")), "ours")]
        qr = [i for i in rows if ss[i]["p50"]]; qs = [float(ss[qr[0]][c]) for c in ("p25", "p50", "p75", "p85", "p95", "p99")] if qr else None
        pl.append(dict(name=p["name"], pos=p["pos"], team=p["team"], sal=sal, csal=int(1.5 * sal), proj=tgt, ssq=qs))
    key = z["g"]; X = v["X"][:, keepk] * (np.array([p["proj"] for p in pl]) / np.maximum(v["X"][:, keepk].mean(0), 0.1))[None, :]
    T = MODE.split("+")
    for t in T:
        if t.startswith("sd"):
            sc = float(t[2:]); mu0 = X.mean(0, keepdims=True); X = np.maximum(mu0 + sc * (X - mu0), 0); X = X * (mu0 / np.maximum(X.mean(0, keepdims=True), 1e-6))
    if "ssq" in T:
        from scipy import stats as _st
        U = (_st.rankdata(X, axis=0) - 0.5) / X.shape[0]; Y = X.copy()
        for j, p in enumerate(pl):
            q = p.get("ssq")
            if not q: continue
            xs = [0.0, 0.25, 0.5, 0.75, 0.85, 0.95, 0.99, 1.0]; ys = [min(0.0, q[0]), *q, q[5] * 1.25]
            Y[:, j] = np.interp(U[:, j], xs, ys)
        X = Y * (np.array([p["proj"] for p in pl]) / np.maximum(Y.mean(0), 0.1))[None, :]
    if "cal25" in T:
        TR = {"RB": (1.15, 1.65), "WR": (1.025, 1.2), "TE": (1.075, 0.95), "QB": (1.0, 0.9)}
        for j, p in enumerate(pl):
            if p["pos"] in TR:
                mm, sc = TR[p["pos"]]; mu0 = X[:, j].mean(); X[:, j] = np.maximum(mu0 * mm + sc * (X[:, j] - mu0), 0)
            p["proj"] = float(X[:, j].mean())
    if "a" in T: X = X[:1000]
    for qi in range(4):
        if f"q{qi}" in T: X = X[500 * qi:500 * (qi + 1)]
    if "b" in T: X = X[1000:]
    if "gf" in T or MODE == "gf" or MODE == "blendgf": import gfactor; X = gfactor.apply(X.astype(np.float32), pl, target=0.22)[0]
    if "kd" in T: from r83 import recorr; X = recorr(X.astype(np.float32), pl, "kd")[0]
    if key not in cachez:
        L, sal = replay.enumerate_lineups(pl, 0); keep = (sal >= min(42000, sal.max() - 8000)) & ((sal <= 49000) if "sal49" in MODE.split("+") else True); L, sal = L[keep], sal[keep]
        mu = np.array([p["proj"] for p in pl], np.float32); zz = dict(L=L, sal=sal, mean=1.5 * mu[L[:, 0]] + mu[L[:, 1:]].sum(1))
        lg = (zz["mean"] - zz["mean"].max()) / 4.0 - (50000 - sal) / 1000 * 1.0; pf = np.exp(lg - lg.max()); pf /= pf.sum()
        nr, _ = near_multi(X, L, fracs=(.97,)); o97 = np.lexsort((-zz["mean"], -nr[.97].astype(float)))
        W = wnear(X, L, pf * 65000); ow = np.lexsort((-zz["mean"], -W[.5])); nrx, _ = near_multi(X, L, fracs=(.90, .99)); o99 = np.lexsort((-zz['mean'], -nrx[.99].astype(float))); o90 = np.lexsort((-zz['mean'], -nrx[.90].astype(float)))
        S = 1.5 * X[:, L[:, 0]] + X[:, L[:, 1:]].sum(2) if len(L) * X.shape[0] < 4e8 and 'p95' in MODE else None
        op95 = np.argsort(-np.percentile(S, 95, axis=0)) if S is not None else o97; del S
        cachez[key] = (L, zz, pf, o97, ow, o99, o90, op95)
    L, zz, pf, o97, ow, o99, o90, op95 = cachez[key]; ac = np.array(act, np.float32); A = 1.5 * ac[L[:, 0]] + ac[L[:, 1:]].sum(1); NF = z["NF"]
    sets = {"150 near97": pick(o97, zz, None, 150, min_uniq=1), "150 w0.5": pick(ow, zz, None, 150, min_uniq=1),
            "150 w0.5 cap1": pick(ow, zz, None, 150, min_uniq=1, mask=pf * NF <= 1)}
    for c in (0.5, 1, 2, 5): sets[f"150 cap{c}"] = pick(o97, zz, None, 150, min_uniq=1, mask=pf * NF <= c)
    for c in (None, 1, 5): sets[f"20 {'near97' if c is None else 'cap' + str(c)}"] = pick(o97, zz, None, 20, min_uniq=1, mask=None if c is None else pf * NF <= c)
    m1 = pf * NF <= 1; posv = np.array([p['pos'] for p in pl]); rbc = posv[L[:, 0]] == 'RB'; nk = (posv[L] == 'K').sum(1)
    sets.update({"3 top3": pick(o97, zz, None, 3, min_uniq=1), "3 top3 cap1": pick(o97, zz, None, 3, min_uniq=1, mask=m1),
                 "3 script3": script3(X, L, zz, pl), "3 script3 cap1": script3(X, L, zz, pl, m1),
                 "1 top1": pick(o97, zz, None, 1, min_uniq=1), "150 1cpt": pick1cpt(o97, zz, 150), "150 rbcpt40": quota(o97, zz, 150, rbc, 40), "150 sal1500x45": quota(o97, zz, 150, zz["sal"] <= 48500, 45), "150 kmax": pick(o97, zz, None, 150, min_uniq=1, mask=nk == 0) if (nk == 0).sum() > 2000 else pick(o97, zz, None, 150, min_uniq=1), "150 nok60": quota(o97, zz, 150, nk == 0, 90), "150 u2 rbcpt40": quota(o97, zz, 150, rbc, 40, 2), "150 u2 noK": pick(o97, zz, None, 150, min_uniq=2, mask=nk == 0), "150 noK rbcpt40": quota(o97, zz, 150, rbc & (nk == 0), 40, 1) if False else quota(np.array([j for j in o97 if nk[j] == 0]), zz, 150, rbc, 40), "150 u2 noK rbcpt40": quota(np.array([j for j in o97 if nk[j] == 0]), zz, 150, rbc, 40, 2), "20 noK": pick(o97, zz, None, 20, min_uniq=1, mask=nk == 0), "3 noK top3": pick(o97, zz, None, 3, min_uniq=1, mask=nk == 0), "1 noK top1": pick(o97, zz, None, 1, min_uniq=1, mask=nk == 0), "150 cptcap25": pick(o97, zz, None, 150, min_uniq=1, cpt_cap=25), "150 cptcap40": pick(o97, zz, None, 150, min_uniq=1, cpt_cap=40), "150 u2 cptcap40": pick(o97, zz, None, 150, min_uniq=2, cpt_cap=40), "150 mean": pick(np.argsort(-zz["mean"]), zz, None, 150, min_uniq=1), "150 near99": pick(o99, zz, None, 150, min_uniq=1), "150 near90": pick(o90, zz, None, 150, min_uniq=1), "150 near97 u2": pick(o97, zz, None, 150, min_uniq=2), "150 near97 u3": pick(o97, zz, None, 150, min_uniq=3), "150 u2 cap5": pick(o97, zz, None, 150, min_uniq=2, mask=pf * NF <= 5), "20 u2": pick(o97, zz, None, 20, min_uniq=2), "20 u3": pick(o97, zz, None, 20, min_uniq=3), "3 top3 u2": pick(o97, zz, None, 3, min_uniq=2), "3 top3 u3": pick(o97, zz, None, 3, min_uniq=3), "150 p95": pick(op95, zz, None, 150, min_uniq=1), "3 cpt3 mean": cpt3(np.argsort(-zz["mean"]), zz), "3 cpt3 near99": cpt3(o99, zz), "20 1cpt": pick1cpt(o97, zz, 20), "3 cpt3": cpt3(o97, zz), "3 script3 total": script3t(X, L, zz, pl), "1 top1 cap1": pick(o97, zz, None, 1, min_uniq=1, mask=m1)})
    fA = z["pts"]; pay = np.concatenate([z["pay"], np.zeros(200)]); cp = np.concatenate([[0], np.cumsum(pay)]); fee = FEE.get(z["cid"], 0)
    for k, p in sets.items():
        Ap = A[np.asarray(p)]; above = np.searchsorted(-fA, -Ap - 0.005, side="right"); tie = np.searchsorted(-fA, -Ap + 0.005, side="right") - above
        prize = (cp[np.minimum(above + tie + 1, len(cp) - 1)] - cp[np.minimum(above, len(cp) - 1)]) / (tie + 1)
        res[k].append(dict(cid=z["cid"], g=z["g"], NF=NF, best=int(above.min()) + 1, top1=int((above < .01 * NF).sum()), solo3=int(((above < 3) & (tie == 0)).any()),
                           top3=int((above < 3).any()), win=int((above == 0).any()), prize=float(prize.sum()), fees=fee * len(p)))
    print(z["cid"], z["g"], NF, "best near97", res["150 near97"][-1]["best"], "cap1", res["150 cap1"][-1]["best"], "cap5", res["150 cap5"][-1]["best"], flush=True)
pickle.dump(dict(res), open(os.path.join(sdload.CACHE, f"r151_{MODE}.pkl"), "wb"))
print(f"\n{'arm':16} contests  best-rank med  top1% picks  any top3  solo top3  wins   prize/fees")
for k, v in res.items():
    b = [x["best"] / x["NF"] for x in v]
    print(f"{k:16} {len(v):3}  {np.median([x['best'] for x in v]):8.0f} ({np.median(b) * 100:.2f}%)  {np.mean([x['top1'] for x in v]):6.2f}  {sum(x['top3'] for x in v):4}  {sum(x['solo3'] for x in v):4}  {sum(x['win'] for x in v):4}   {sum(x['prize'] for x in v) / max(1, sum(x['fees'] for x in v)):.2f}")
