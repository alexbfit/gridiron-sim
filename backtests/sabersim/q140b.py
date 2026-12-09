"""Q140 (round 163): real Showdown field duplication on the 53 real 2024 contests vs the t4 softmax sampler on the same game
(our projections, real salaries). Stats: distinct share, dup share (entries whose lineup has >1 copy), max copies, top-10 copies share."""

import os, sys, csv, collections
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "showdown"))
import numpy as np, pickle
import replay
from select_lab import pick
from near28 import near_multi
from r88 import wnear
import sdload
FEE = {r["contest_id"]: float(r["entry_fee"]) for r in csv.DictReader(open(os.path.join(sdload.ROOT, "contests_index.csv")))}
G = pickle.load(open(os.path.join(paths.cache("showdown"), "props_synthk2_2024.pkl"), "rb"))
MODE = "ours"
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
    L, sal = replay.enumerate_lineups(pl, 0); keep = sal >= min(42000, sal.max() - 8000); L, sal = L[keep], sal[keep]
    mu = np.array([p["proj"] for p in pl], np.float32); mean = 1.5 * mu[L[:, 0]] + mu[L[:, 1:]].sum(1)
    NF = z["NF"]; rows = []
    def st(keys):
        c = np.array(sorted(collections.Counter(keys).values(), reverse=True)); return (len(c) / NF, c[c > 1].sum() / NF, c[0] / NF * 1000, c[:10].sum() / NF)
    ss = z["ss"]; rk = [(ss[l[0]]["name"],) + tuple(sorted(ss[i]["name"] for i in l[1:])) for l in z["lu"]]
    r = st(rk)
    out = [r]
    def pfT(T):
        lg = (mean - mean.max()) / T - (50000 - sal) / 1000 * 1.0; p = np.exp(lg - lg.max()); return p / p.sum()
    P = {T: pfT(T) for T in (1.0, 1.5, 2.0, 4.0, 5.0, 6.0, 8.0)}
    for Tb in (4.0, 5.0, 6.0, 8.0):
        for Th in (1.0, 1.5, 2.0):
            for sh in (0.05, 0.1, 0.2, 0.3):
                pf = (1 - sh) * P[Tb] + sh * P[Th]; idx = np.random.default_rng(3).choice(len(pf), size=NF, p=pf); out.append(st(idx.tolist()))
    res[NF].append(out)
    print(z["cid"], NF, flush=True)
A = [np.array(o) for v in res.values() for o in v]; A = np.array(A)
for lo, hi in ((0, 3000), (3000, 8000), (8000, 1e9)):
    m = np.array([lo <= NF < hi for NF, v in res.items() for _ in v])
    print(f"NF {lo}-{hi} n {m.sum()}: (distinct, dup share, max copies per 1K, top10 share)")
    labs = ["real"] + [f"Tb{Tb} Th{Th} s{sh}" for Tb in (4, 5, 6, 8) for Th in (1, 1.5, 2) for sh in (.05, .1, .2, .3)]
    R0 = A[m, 0].mean(0); err = []
    for i, lab in enumerate(labs[1:], 1):
        M = A[m, i].mean(0); e = np.abs(M - R0) / R0; err.append((e.sum(), lab, M))
    print("  real", np.round(R0, 3))
    for e, lab, M in sorted(err, key=lambda t: t[0])[:4]: print(f"  {lab:18} err {e:.2f}", np.round(M, 3))
