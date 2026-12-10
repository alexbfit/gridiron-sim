"""Round 180 (Q502, Showdown side): big-hit odds in the real big 2024 Showdown rooms (SNF $3 PA 20-max ~79K, $0.5 mini-MAX 150-max
~118-142K, others), joined to the night set props_synthk2_night_2024 (pre-kickoff -2h props). Our near97 sets graded on the REAL
field and REAL (tie-split) payouts. Also reports how the real 1st prize was split (dupes of the winning score)."""
import os, sys, csv, collections, pickle
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "showdown"))
import numpy as np
import replay
from select_lab import pick
from near28 import near_multi
import sdload
from sdload import norm, NICK
from cover import hits, cover_pick
def cpt3(order, z):
    out, seen = [], set()
    for j in order:
        c = int(z["L"][j, 0])
        if c not in seen: seen.add(c); out.append(int(j))
        if len(out) == 3: break
    return out
FEE = {r["contest_id"]: (float(r["entry_fee"]), int(r["max_per_user"]), r["name"]) for r in csv.DictReader(open("/home/user/sslb/contests_index.csv"))}
SH = os.path.join(paths.cache("showdown"))
G = pickle.load(open(os.path.join(SH, "props_synthk2_sc_2024.pkl"), "rb")); N = pickle.load(open(os.path.join(SH, "props_synthk2_night_2024.pkl"), "rb"))
FIX = {"LA": "LAR"}
def teams(v): return frozenset(FIX.get(p["team"], p["team"]) for p in v["pl"])
TM = {teams(v): ("night", g) for g, v in N.items()}; TM.update({teams(v): ("day", g) for g, v in G.items()})
Z = sdload.load(); MINNF = int(os.environ.get("MINNF", 20000)); res = collections.defaultdict(list); cache = {}
for z in Z:
    if z["NF"] < MINNF: continue
    key = TM.get(frozenset(z["teams"]))
    if key is None: print("nomatch", z["cid"], z["slate"][:50], z["NF"]); continue
    v = (N if key[0] == "night" else G)[key[1]]; ss = z["ss"]; byn = {}
    for i, r in enumerate(ss): byn.setdefault(norm(r["name"]), []).append(i)
    pl, act, keepk = [], [], []
    for k, p in enumerate(v["pl"]):
        tm = FIX.get(p["team"], p["team"])
        rows = [i for i, r in enumerate(ss) if r["name"] == NICK.get(tm)] if p["pos"] == "DST" else [i for i in byn.get(norm(p["name"]), []) if ss[i]["team"] in (tm, p["team"])] or byn.get(norm(p["name"]), [])
        if not rows: continue
        sal = min(int(ss[i]["salary"]) for i in rows); pid = {ss[i]["pid"] for i in rows}
        idx = [i for i, r in enumerate(ss) if r["pid"] in pid]
        a = next((z["act_ss"][i] for i in idx if i in z["act_ss"]), p["act"])
        keepk.append(k); act.append(a); pl.append(dict(name=p["name"], pos=p["pos"], team=tm, sal=sal, csal=int(1.5 * sal), proj=p["proj"]))
    ck = (key, tuple(keepk))
    if ck not in cache:
        X = v["X"][:, keepk]; L, sal = replay.enumerate_lineups(pl, 0); kp = sal >= min(42000, sal.max() - 8000); L, sal = L[kp], sal[kp]
        mu = np.array([p["proj"] for p in pl], np.float32); zz = dict(L=L, sal=sal, mean=1.5 * mu[L[:, 0]] + mu[L[:, 1:]].sum(1))
        lg = (zz["mean"] - zz["mean"].max()) / 4.0 - (50000 - sal) / 1000 * 1.0; pf = np.exp(lg - lg.max()); pf /= pf.sum()
        nr, _ = near_multi(X, L, fracs=(.97,)); o97 = np.lexsort((-zz["mean"], -nr[.97].astype(float))); cache[ck] = (L, zz, pf, o97, hits(X, L, o97))
    L, zz, pf, o97, (cand, H) = cache[ck]; ac = np.array(act, np.float32); A = 1.5 * ac[L[:, 0]] + ac[L[:, 1:]].sum(1); NF = z["NF"]
    fee, mx, name = FEE.get(z["cid"], (0, 0, "?"))
    sets = {f"{n} near97": pick(o97, zz, None, n, min_uniq=1) for n in (3, 20, 150)}
    sets.update({f"{n} cap5": pick(o97, zz, None, n, min_uniq=1, mask=pf * NF <= 5) for n in (3, 20, 150)}); sets["3 cpt3"] = cpt3(o97, zz)
    sets.update({f"{n} g1.0": cover_pick(cand, H, L, n) for n in (3, 20, 150)})  # Q576: roadmap g1.0 cover
    fA = z["pts"]; pay = np.concatenate([z["pay"], np.zeros(200)]); cp = np.concatenate([[0], np.cumsum(pay)])
    top = fA[0]; ntop = int((np.abs(fA - top) < .005).sum()); undup1 = float(z["pay"][:ntop].sum())
    print(f"{z['cid']} {z['slate'][11:50]:40} {name[:46]:46} ${fee} max{mx} NF {NF} 1st {top:.2f} x{ntop} realized1st ${z['pay'][0]:.0f} (pool for 1st-tie ${undup1:.0f}); n players {len(pl)}/{len(v['pl'])}; best possible {A.max():.2f}", flush=True)
    for k, p in sets.items():
        Ap = A[np.asarray(p)]; above = np.searchsorted(-fA, -Ap - 0.005, side="right"); tie = np.searchsorted(-fA, -Ap + 0.005, side="right") - above
        prize = (cp[np.minimum(above + tie + 1, len(cp) - 1)] - cp[np.minimum(above, len(cp) - 1)]) / (tie + 1)
        res[k].append(dict(cid=z["cid"], NF=NF, fee=fee, mx=mx, best=int(above.min()) + 1, maxprize=float(prize.max()), prize=float(prize.sum()), n=len(p),
                           top1=int((above < .01 * NF).sum()), solo3=int(((above < 3) & (tie == 0)).any()), solo1=int(((above == 0) & (tie == 0)).any()),
                           top3=int((above < 3).any()), top10=int((above < 10).any())))
        print(f"   {k:12} best {int(above.min()) + 1:7}  top1% {res[k][-1]['top1']:4}  max single prize ${prize.max():8.0f}  total ${prize.sum():8.0f}", flush=True)
pickle.dump(dict(res), open(os.path.join(sdload.CACHE, os.environ.get("OUTPKL", "r180.pkl")), "wb"))
print("summary per room-week (real field, real tie-split payouts): mean max single prize | P(max >= $1K) | P(solo 1st) | P(any top 3) | P(any top 10) | mean total prize / cost")
for k in sorted(res, key=lambda k: (int(k.split()[0]), k)):
    r = res[k]; m = lambda f: np.mean([x[f] for x in r]); cost = sum(x["fee"] * x["n"] for x in r)
    print(f"  {k:12} n {len(r):3}  max ${m('maxprize'):8.0f}  P(>=1K) {np.mean([x['maxprize'] >= 1000 for x in r]):.3f}  solo1 {m('solo1'):.3f}  top3 {m('top3'):.3f}  top10 {m('top10'):.3f}  return {sum(x['prize'] for x in r) / max(cost, 1e-9):.2f}x")
