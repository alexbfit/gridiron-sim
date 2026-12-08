"""Round 150: Showdown rules graded on 19 REAL 2024 Showdown fields (SaberSim archive, 11 games, 1.2K-12K entries), with real DK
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
FEE = {r["contest_id"]: float(r["entry_fee"]) for r in csv.DictReader(open(os.path.join(sdload.ROOT, "contests_index.csv")))}
G = pickle.load(open(os.path.join(paths.cache("showdown"), "props_synthk2_2024.pkl"), "rb"))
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
        pl.append(dict(name=p["name"], pos=p["pos"], team=p["team"], sal=sal, csal=int(1.5 * sal), proj=p["proj"]))
    key = z["g"]
    if key not in cachez:
        L, sal = replay.enumerate_lineups(pl, 0); keep = sal >= min(42000, sal.max() - 8000); L, sal = L[keep], sal[keep]
        mu = np.array([p["proj"] for p in pl], np.float32); zz = dict(L=L, sal=sal, mean=1.5 * mu[L[:, 0]] + mu[L[:, 1:]].sum(1))
        lg = (zz["mean"] - zz["mean"].max()) / 4.0 - (50000 - sal) / 1000 * 1.0; pf = np.exp(lg - lg.max()); pf /= pf.sum()
        nr, _ = near_multi(v["X"][:, keepk], L, fracs=(.97,)); o97 = np.lexsort((-zz["mean"], -nr[.97].astype(float)))
        W = wnear(v["X"][:, keepk], L, pf * 65000); ow = np.lexsort((-zz["mean"], -W[.5])); cachez[key] = (L, zz, pf, o97, ow)
    L, zz, pf, o97, ow = cachez[key]; ac = np.array(act, np.float32); A = 1.5 * ac[L[:, 0]] + ac[L[:, 1:]].sum(1); NF = z["NF"]
    sets = {"150 near97": pick(o97, zz, None, 150, min_uniq=1), "150 w0.5": pick(ow, zz, None, 150, min_uniq=1),
            "150 w0.5 cap1": pick(ow, zz, None, 150, min_uniq=1, mask=pf * NF <= 1)}
    for c in (0.5, 1, 2, 5): sets[f"150 cap{c}"] = pick(o97, zz, None, 150, min_uniq=1, mask=pf * NF <= c)
    for c in (None, 1, 5): sets[f"20 {'near97' if c is None else 'cap' + str(c)}"] = pick(o97, zz, None, 20, min_uniq=1, mask=None if c is None else pf * NF <= c)
    m1 = pf * NF <= 1
    sets.update({"3 top3": pick(o97, zz, None, 3, min_uniq=1), "3 top3 cap1": pick(o97, zz, None, 3, min_uniq=1, mask=m1),
                 "3 script3": script3(v["X"][:, keepk], L, zz, pl), "3 script3 cap1": script3(v["X"][:, keepk], L, zz, pl, m1),
                 "1 top1": pick(o97, zz, None, 1, min_uniq=1), "1 top1 cap1": pick(o97, zz, None, 1, min_uniq=1, mask=m1)})
    fA = z["pts"]; pay = np.concatenate([z["pay"], np.zeros(200)]); cp = np.concatenate([[0], np.cumsum(pay)]); fee = FEE.get(z["cid"], 0)
    for k, p in sets.items():
        Ap = A[np.asarray(p)]; above = np.searchsorted(-fA, -Ap - 0.005, side="right"); tie = np.searchsorted(-fA, -Ap + 0.005, side="right") - above
        prize = (cp[np.minimum(above + tie + 1, len(cp) - 1)] - cp[np.minimum(above, len(cp) - 1)]) / (tie + 1)
        res[k].append(dict(cid=z["cid"], g=z["g"], NF=NF, best=int(above.min()) + 1, top1=int((above < .01 * NF).sum()), solo3=int(((above < 3) & (tie == 0)).any()),
                           top3=int((above < 3).any()), win=int((above == 0).any()), prize=float(prize.sum()), fees=fee * len(p)))
    print(z["cid"], z["g"], NF, "best near97", res["150 near97"][-1]["best"], "cap1", res["150 cap1"][-1]["best"], "cap5", res["150 cap5"][-1]["best"], flush=True)
pickle.dump(dict(res), open(os.path.join(sdload.CACHE, "r150.pkl"), "wb"))
print(f"\n{'arm':16} contests  best-rank med  top1% picks  any top3  solo top3  wins   prize/fees")
for k, v in res.items():
    b = [x["best"] / x["NF"] for x in v]
    print(f"{k:16} {len(v):3}  {np.median([x['best'] for x in v]):8.0f} ({np.median(b) * 100:.2f}%)  {np.mean([x['top1'] for x in v]):6.2f}  {sum(x['top3'] for x in v):4}  {sum(x['solo3'] for x in v):4}  {sum(x['win'] for x in v):4}   {sum(x['prize'] for x in v) / max(1, sum(x['fees'] for x in v)):.2f}")
