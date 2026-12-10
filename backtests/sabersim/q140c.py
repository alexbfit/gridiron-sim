"""Q140c: does our t4 field model know which Showdown lineups the real field duplicates? 53 real 2024 contests."""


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
        pl.append(dict(name=p["name"], pos=p["pos"], team=p["team"], sal=sal, csal=int(1.5 * sal), proj=tgt, ssq=qs, sp=sp))
    key = z["g"]; X = v["X"][:, keepk] * (np.array([p["proj"] for p in pl]) / np.maximum(v["X"][:, keepk].mean(0), 0.1))[None, :]
    L, sal = replay.enumerate_lineups(pl, 0); keep = sal >= min(42000, sal.max() - 8000); L, sal = L[keep], sal[keep]
    mu = np.array([p["proj"] for p in pl], np.float32); mean = 1.5 * mu[L[:, 0]] + mu[L[:, 1:]].sum(1)
    NF = z["NF"]; ss = z["ss"]
    nm = [p["name"] for p in pl]
    key = lambda c, f: (c,) + tuple(sorted(f))
    real = collections.Counter(key(ss[l[0]]["name"], [ss[i]["name"] for i in l[1:]]) for l in z["lu"])
    rc = np.array([real.get(key(nm[l[0]], [nm[i] for i in l[1:]]), 0) for l in L])
    from scipy.stats import spearmanr
    spv = np.array([p["sp"] for p in pl], np.float32); means = {"ours": mean, "ss": 1.5 * spv[L[:, 0]] + spv[L[:, 1:]].sum(1)}
    for src in ("ours", "ss"):
     for T in (4.0, 2.0):
      mm = means[src]; lg = (mm - mm.max()) / T - (50000 - sal) / 1000 * 1.0; pf = np.exp(lg - lg.max()); pf /= pf.sum(); mc = pf * NF
      top = np.argsort(-mc)[:200]; topr = np.argsort(-rc)[:20]
      res[(src, T, NF)].append((spearmanr(mc[top], rc[top])[0], (rc[mc > 5] > 5).mean() if (mc > 5).any() else np.nan, (mc[topr] > 5).mean(), rc.sum() / NF, rc[topr].sum() / NF, np.isin(topr, np.argsort(-mc)[:50]).mean()))
    print(z["cid"], NF, flush=True)
print("cols: spearman(model, real copies) over model top-200 | P(real>5 given model>5) | P(model>5 given real top-20) | matched share | real top-20 share | real top-20 inside model top-50")
for src in ("ours", "ss"):
  for T in (4.0, 2.0):
    for lo, hi in ((0, 3000), (3000, 8000), (8000, 1e9)):
        A = np.array([o for (s_, t_, NF), v in res.items() if s_ == src and t_ == T and lo <= NF < hi for o in v])
        print(src, T, lo, hi, len(A), np.round(np.nanmean(A, 0), 3))
