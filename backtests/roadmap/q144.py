"""Q144 (roadmap, game theory): same lineup in several small contests vs several lineups in one, Showdown, on real fields.
Each real 2024 board is subsampled into independent small rooms (200 / 1K) with the real payout curve pooled per rank block
(prize pool per entry kept). Arms per game: A = top-3 (near97, min-uniq 1) in one room; B = the top-1 in 3 rooms; C = the 3 lineups one
per room; D = script3 one per room. 3 entries each. Metrics: expected solo top-3, P(>=1 solo top-3), prize/$ , win count.
Old doc: Q190 (roadmap, game theory): Showdown captain leverage = P_sim(player is the slate top scorer) / modelled CPT ownership
(sum of the r151 field-model weights pf over lineups with that CPT; pre-lock, since the archive has no real CPT own). Arms: near97 order
re-keyed as log(1 + near97 count) + b * log(leverage of the lineup CPT), b 0 / .25 / .5 / 1, at 150 / 20 / 3 (min-uniq 1). Run modes
ours+a / ours+b (draw halves) for noise. Built on main's r151.py.
Original r151 doc: Round 151 (argv mode ours|blend|ss): R150 with the sim draws rescaled per player to our mean, the 50/50 blend with SaberSim's mean, or SaberSim's mean (projections in ranking follow the same). Round 150: Showdown rules graded on 19 REAL 2024 Showdown fields (SaberSim archive, 11 games, 1.2K-12K entries), with real DK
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

import sdload
def script3(X, L, z, pl, mask=None):
    tm = sorted({p["team"] for p in pl}); off = lambda t: X[:, [i for i, p in enumerate(pl) if p["team"] == t and p["pos"] in ("QB", "RB", "WR", "TE")]].sum(1)
    mg = off(tm[0]) - off(tm[1]); q = np.quantile(mg, [1 / 3, 2 / 3]); out = []
    for m in (mg <= q[0], (mg > q[0]) & (mg <= q[1]), mg > q[1]):
        n2, _ = near_multi(X[m], L, fracs=(.97,)); o2 = np.lexsort((-z["mean"], -n2[.97].astype(float)))
        out.append(next(int(j) for j in o2 if int(j) not in out and (mask is None or mask[j])))
    return out
FEE2 = {r["contest_id"]: float(r["entry_fee"]) for r in csv.DictReader(open("/home/user/lb/contests_index.csv"))}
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
        pl.append(dict(name=p["name"], pos=p["pos"], team=p["team"], sal=sal, csal=int(1.5 * sal), proj=tgt))
    key = z["g"]; X = v["X"][:, keepk] * (np.array([p["proj"] for p in pl]) / np.maximum(v["X"][:, keepk].mean(0), 0.1))[None, :]
    T = MODE.split("+")
    if "a" in T: X = X[:1000]
    if "b" in T: X = X[1000:]
    if "gf" in T or MODE == "gf" or MODE == "blendgf": import gfactor; X = gfactor.apply(X.astype(np.float32), pl, target=0.22)[0]
    if "kd" in T: from r83 import recorr; X = recorr(X.astype(np.float32), pl, "kd")[0]
    if key not in cachez:
        L, sal = replay.enumerate_lineups(pl, 0); keep = (sal >= min(42000, sal.max() - 8000)) & ((sal <= 49000) if "sal49" in MODE.split("+") else True); L, sal = L[keep], sal[keep]
        mu = np.array([p["proj"] for p in pl], np.float32); zz = dict(L=L, sal=sal, mean=1.5 * mu[L[:, 0]] + mu[L[:, 1:]].sum(1))
        lg = (zz["mean"] - zz["mean"].max()) / 4.0 - (50000 - sal) / 1000 * 1.0; pf = np.exp(lg - lg.max()); pf /= pf.sum()
        nr, _ = near_multi(X, L, fracs=(.97,)); o97 = np.lexsort((-zz["mean"], -nr[.97].astype(float)))
        cachez[key] = (L, zz, pf, o97, None)
    L, zz, pf, o97, ow = cachez[key]; ac = np.array(act, np.float32); A = 1.5 * ac[L[:, 0]] + ac[L[:, 1:]].sum(1); NF = z["NF"]

    o1 = pick(o97, zz, None, 3, min_uniq=1); s3 = script3(X, L, zz, pl)
    fA = z["pts"]; pay = z["pay"]; rng = np.random.default_rng(int(z["cid"]) % 100000)
    for S in (200, 1000):
        if S > NF // 2: continue
        bl = np.array_split(np.arange(NF), S); pS = np.array([pay[b].sum() for b in bl]) * S / NF / FEE2[z["cid"]]  # in entry-fee units
        def room(lus):
            f = np.sort(fA[rng.choice(NF, S - len(lus), replace=False)])[::-1]
            Ap = A[np.asarray(lus)]; allp = np.sort(np.concatenate([f, Ap]))[::-1]; out = []
            for a in Ap:
                above = int((allp > a + .005).sum()); tie = int((np.abs(allp - a) <= .005).sum()) - 1
                pr = pS[above: above + tie + 1].sum() / (tie + 1) if above < S else 0.0
                out.append((pr, above < 3 and tie == 0, above == 0 and tie == 0))
            return out
        for rep in range(100):
            arms = {"A 3x1room": room(o1), "B top1x3rooms": room(o1[:1]) + room(o1[:1]) + room(o1[:1]),
                    "C 3 spread": room(o1[:1]) + room(o1[1:2]) + room(o1[2:3]), "D script3 spread": room(s3[:1]) + room(s3[1:2]) + room(s3[2:3])}
            for k, v in arms.items():
                res[(S, k)].append(dict(cid=z["cid"], g=z["g"], rep=rep, prize=sum(x[0] for x in v), solo3=sum(x[1] for x in v), any3=int(any(x[1] for x in v)), win=sum(x[2] for x in v)))
    print(z["cid"], z["g"], NF, flush=True)
pickle.dump(dict(res), open(os.path.join(sdload.CACHE, f"q144_{MODE}.pkl"), "wb"))
import pandas as pd
rows = [dict(S=k[0], arm=k[1], **x) for k, v in res.items() for x in v]; df = pd.DataFrame(rows)
fee = 1.0  # per entry; payouts are real $3 or $0.5 rooms, so normalise: prize per entry-fee unit
for S, g in df.groupby("S"):
    print(f"\nroom size {S}  (contests {g.cid.nunique()}, 100 field draws each)")
    t = g.groupby("arm").agg(prize=("prize", "mean"), solo3=("solo3", "mean"), any3=("any3", "mean"), win=("win", "mean"))
    # paired per-contest difference vs A
    pv = g.groupby(["arm", "cid"]).any3.mean().unstack(0); base = pv["A 3x1room"]
    t["any3_d_vs_A"] = [(pv[a] - base).mean() for a in t.index]; t["games_better"] = [((pv[a] - base) > 0).sum() for a in t.index]; t["games_worse"] = [((pv[a] - base) < 0).sum() for a in t.index]
    print(t.round(4).to_string())
