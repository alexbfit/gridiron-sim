"""Q136 (researcher): rank Showdown lineups by an estimate of P(solo top-3): per draw the lineup beats the 3rd-best score of a sampled field (pf model, NF entries)\ntimes P(no field copy) = exp(-NF*pf). Arms vs near97 u2 base, w0.5 (near/(1+copies)^.5), and p3 (no copy term); n 150 / 20 / 3, over the top 4000 near97. Built on q260_sd.py."""
"""Q260 (GT): Showdown 150 picked to maximize P(any 1st) vs a field bar, vs near97 u2. Bar per draw = max of one sampled field of NF lineups from the pf model.
Greedy over the top 4000 near97 lineups (u2 diversity kept): add the lineup that wins (beats the bar) in the most still-uncovered draws, tie-break near97 order.
Old: Q236 (researcher, GT): injury tags as a near97 TIE-BREAK on the 53 real Showdown contests: tb score = #Q-tagged - #promoted backups
in the lineup, used after the near97 count and before projection. Arms base / tb / anti (reversed sign, control); min_uniq 2 (and 1 at 150). Mode ours+a / ours+b.
Old doc: Q231 (researcher): Q218 oracle mix applied to ONE position group at a time: grpQB, grpRB, grpWR12 (top-2 WR per team by our proj), grpWR3TE, grpKD (K+DST), grpCHEAP (FLEX salary < $4K). Mode e.g. ours+orc10+grpRB+a.
Q218 part 1: price projection quality in Showdown: our means mixed with the solved actual, proj = (1-w) ours + w act, w from MODE
"orcNN+a" (NN = 100w). Draws rescaled to the new means as in r151. Arms near97 all / 0-97. Old doc: Q222: near97 restricted to projection-percentile bands of the enumerated pool (our means): all, 80-97, 85-99, 90-99, 0-97.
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
import injtags
def script3(X, L, z, pl, mask=None):
    tm = sorted({p["team"] for p in pl}); off = lambda t: X[:, [i for i, p in enumerate(pl) if p["team"] == t and p["pos"] in ("QB", "RB", "WR", "TE")]].sum(1)
    mg = off(tm[0]) - off(tm[1]); q = np.quantile(mg, [1 / 3, 2 / 3]); out = []
    for m in (mg <= q[0], (mg > q[0]) & (mg <= q[1]), mg > q[1]):
        n2, _ = near_multi(X[m], L, fracs=(.97,)); o2 = np.lexsort((-z["mean"], -n2[.97].astype(float)))
        out.append(next(int(j) for j in o2 if int(j) not in out and (mask is None or mask[j])))
    return out
FEE = {r["contest_id"]: float(r["entry_fee"]) for r in csv.DictReader(open("/home/user/lb/contests_index.csv"))}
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
        wo = next((int(t[3:]) / 100 for t in MODE.split("+") if t.startswith("orc")), 0.0)
        pl.append(dict(name=p["name"], pos=p["pos"], team=p["team"], sal=sal, csal=int(1.5 * sal), proj=tgt))
    grp = next((t[3:] for t in MODE.split("+") if t.startswith("grp")), None)
    wr12 = set()
    for tm in {q["team"] for q in pl}:
        w = sorted([j for j, q in enumerate(pl) if q["team"] == tm and q["pos"] == "WR"], key=lambda j: -pl[j]["proj"]); wr12 |= set(w[:2])
    for j, q in enumerate(pl):
        inside = {None: True, "QB": q["pos"] == "QB", "RB": q["pos"] == "RB", "WR12": j in wr12, "WR3TE": (q["pos"] == "WR" and j not in wr12) or q["pos"] == "TE",
                  "KD": q["pos"] in ("K", "DST", "DEF", "D"), "CHEAP": q["sal"] < 4000}[grp]
        if inside: q["proj"] = (1 - wo) * q["proj"] + wo * act[j]
    res["grpn"].append(sum(1 for j, q in enumerate(pl) if True))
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
        nr, _ = near_multi(X, L, fracs=(.97,))
        y, w = injtags.wk(z["date"])
        tg = np.array([(1 if injtags.tag(y, w, p["team"], p["name"]) == "Q" else 0) - (1 if p["pos"] in ("RB", "WR", "TE") and injtags.promoted(y, w, p["team"], p["pos"], p["name"]) == "promoted" else 0) for p in pl], float)
        tb = tg[L].sum(1); res["ntag"].append(dict(q=int((tg > 0).sum()), pr=int((tg < 0).sum())))
        o97 = {"base": np.lexsort((-zz["mean"], -nr[.97].astype(float))), "tb": np.lexsort((-zz["mean"], -tb, -nr[.97].astype(float))), "anti": np.lexsort((-zz["mean"], tb, -nr[.97].astype(float)))}
        cachez[key] = (L, zz, pf, o97, nr)
    from scipy.stats import spearmanr; res["corr"].append(dict(c=spearmanr([p["proj"] for p in pl], act)[0]))
    L, zz, pf, o97, nr = cachez[key]; ac = np.array(act, np.float32); A = 1.5 * ac[L[:, 0]] + ac[L[:, 1:]].sum(1); NF = z["NF"]
    pr = (zz["mean"].argsort().argsort() / len(L)); sets = {}
    o = o97["base"]; sets = {}
    rng = np.random.default_rng(5); fi = rng.choice(len(L), size=min(NF, 20000), p=pf)
    Xf = X.astype(np.float32); sc = lambda idx: 1.5 * Xf[:, L[idx, 0]] + sum(Xf[:, L[idx, c]] for c in range(1, 6))
    fsc = sc(fi); bar3 = np.sort(fsc, 1)[:, -3]; cand = o[:4000]; cs = sc(cand)
    copies = NF * pf[cand]; p3 = (cs > bar3[:, None]).mean(0); est = p3 * np.exp(-copies)
    near = nr[.97][cand].astype(float); w05 = near / (1 + copies) ** .5
    ordr = lambda v: cand[np.lexsort((np.arange(len(cand)), -v))]
    for n in (150, 20, 3):
        sets[f"{n} base"] = pick(o, zz, None, n, min_uniq=2)
        sets[f"{n} w0.5"] = pick(ordr(w05), zz, None, n, min_uniq=2)
        sets[f"{n} solo3"] = pick(ordr(est), zz, None, n, min_uniq=2)
        sets[f"{n} p3"] = pick(ordr(p3), zz, None, n, min_uniq=2)
    fA = z["pts"]; pay = np.concatenate([z["pay"], np.zeros(200)]); cp = np.concatenate([[0], np.cumsum(pay)])
    for k, p in sets.items():
        Ap = A[np.asarray(p)]; above = np.searchsorted(-fA, -Ap - 0.005, side="right"); tie = np.searchsorted(-fA, -Ap + 0.005, side="right") - above
        prize = (cp[np.minimum(above + tie + 1, len(cp) - 1)] - cp[np.minimum(above, len(cp) - 1)]) / (tie + 1)
        res[k].append(dict(cid=z["cid"], g=z["g"], NF=NF, best=int(above.min()) + 1, top1=int((above < .01 * NF).sum()), solo3=int(((above < 3) & (tie == 0)).any()), prize=float(prize.sum())))
    print(z["cid"], flush=True)
pickle.dump(dict(res), open(os.path.join(sdload.CACHE, f"q136_{MODE}.pkl"), "wb"))
for k, v in res.items():
    if k in ("grpn", "ntag", "cover"): continue
    if k == "corr": print("mean within-game Spearman proj vs act", round(float(np.mean([x["c"] for x in v])), 3)); continue
    n = int(k.split()[0]); print(f"{k:10} top-1% per entry {sum(x['top1'] for x in v) / (n * len(v)):.4f}  solo3 {sum(x['solo3'] for x in v):3}  prize {sum(x['prize'] for x in v):9.0f}  med best {np.median([x['best'] / x['NF'] for x in v]) * 100:.2f}%")
