"""Q576 (= q556_sd.py + best single payout, solo 1st, room max payout). Q556 Showdown: Q550's g1.0 cover rule for a 20-entry Showdown, judged on REAL outcomes of the 53 real 2024 Showdown contests (SaberSim
archive fields, real fees/payouts; players and props means from props_synthk2_sc, draws from q556_build.py: 3 independent 10k sets).
Per contest x selection set: near97 order on that set; arms
  base   = near97 u2 20 distinct (q370's 20)
  base1  = near97 u1 20
  g1.0   = greedy cover over the top 4000 near97 lineups: each pick adds the most uncovered draws with total >= t, t = E[max over those 4000]
  g1.0u2 = same with the u2 diversity rule
Real metrics: best rank / NF, best - real 10th, picks in the real top 1%, win, prize (merge-and-pay, tie split), mean field pct.
Re-draw control = base picked on another set. Only 2024 has real contests."""
import os, sys, csv, collections
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "showdown"))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "sabersim"))
import numpy as np, pickle, pandas as pd
import replay
from select_lab import pick
from near28 import near_multi
import sdload
FEE = {r["contest_id"]: float(r["entry_fee"]) for r in csv.DictReader(open("/home/user/lb/contests_index.csv"))}
SETS = [pickle.load(open(f"/home/user/q556/sd10k_{s}.pkl", "rb")) for s in (1, 2, 3)]
Z = [z for z in sdload.load() if z.get("g")]; rows = []
def greedy(H, n, L=None, u=0):
    cov = np.zeros(H.shape[0], bool); out, sets = [], []; alive = np.ones(H.shape[1], bool)
    for _ in range(n):
        g = (H & ~cov[:, None]).sum(0) - np.arange(H.shape[1]) * 1e-6; g[~alive] = -np.inf
        while True:
            j = int(np.argmax(g))
            if not np.isfinite(g[j]): return out
            s = set(int(x) for x in L[j, 1:]) | {(-1, int(L[j, 0]))}
            if u and any(len(s - t) < u for t in sets): g[j] = -np.inf; alive[j] = False; continue
            break
        out.append(j); sets.append(s); alive[j] = False; cov |= H[:, j]
    return out
for z in Z:
    G0 = SETS[0][z["g"]]; ss = z["ss"]; pidlast = {}
    for i, r in enumerate(ss): pidlast[r["pid"]] = i
    pl, act = [], []; keepk = [k for k in range(len(G0["pl"])) if k in z["map"]]
    for k in keepk:
        p = G0["pl"][k]; nm = ss[z["map"][k]]["name"]; rr = [i for i, r in enumerate(ss) if r["name"] == nm and r["team"] == ss[z["map"][k]]["team"]]
        sal = min(int(ss[i]["salary"]) for i in rr); ids = {pidlast[ss[i]["pid"]] for i in rr}
        act.append(next((z["act_ss"][i] for i in ids if i in z["act_ss"]), p["act"])); pl.append(dict(name=p["name"], pos=p["pos"], team=p["team"], sal=sal, csal=int(1.5 * sal), proj=p["proj"]))
    L, sal = replay.enumerate_lineups(pl, 0); keep = sal >= min(42000, sal.max() - 8000); L = L[keep]
    mu = np.array([p["proj"] for p in pl], np.float32); zz = dict(L=L, mean=1.5 * mu[L[:, 0]] + mu[L[:, 1:]].sum(1))
    ac = np.array(act, np.float32); A = 1.5 * ac[L[:, 0]] + ac[L[:, 1:]].sum(1)
    fA = np.sort(np.asarray(z["pts"], float))[::-1]; pay = np.asarray(z["pay"], float); NF = z["NF"]; fee = FEE.get(str(z["cid"]), 0.0)
    def mp(ours):
        allp = np.sort(np.concatenate([fA, ours]))[::-1]; pp = np.concatenate([np.sort(pay)[::-1], np.zeros(len(ours) + 5)]); cp = np.concatenate([[0], np.cumsum(pp)])
        above = np.searchsorted(-allp, -ours - .005, side="left"); tie = np.searchsorted(-allp, -ours + .005, side="right") - above
        return (cp[above + tie] - cp[above]) / tie
    t1 = fA[max(0, int(.01 * NF) - 1)]
    for si, S in enumerate(SETS):
        v = S[z["g"]]; X = v["X"][:, keepk] * (mu / np.maximum(v["X"][:, keepk].mean(0), 0.1))[None, :]
        nr, _ = near_multi(X, L, fracs=(.97,)); o = np.lexsort((-zz["mean"], -nr[.97].astype(float)))
        cand = o[:4000]; T = replay.lscores(X, L[cand]); H = T >= T.max(1).mean()
        arms = {"base": pick(o, zz, None, 20, min_uniq=2), "base1": pick(o, zz, None, 20, min_uniq=1),
                "g1.0": [int(cand[j]) for j in greedy(H, 20, L[cand])], "g1.0u2": [int(cand[j]) for j in greedy(H, 20, L[cand], u=2)]}
        for arm, ix in arms.items():
            a = A[np.asarray(ix)]; pz = mp(a)
            rows.append(dict(cid=z["cid"], date=z["date"], NF=NF, fee=fee, draw=si, arm=arm, best_rank=int(np.searchsorted(-fA, -a.max(), side="left") + 1),
                             g10=a.max() - fA[min(9, len(fA) - 1)], top1=int((a >= t1).sum()), win=float(a.max() >= fA[0]), prize=float(pz.sum()), top=float(pz.max()), solo1=float(a.max() > fA[0] + .005), maxpay=float(pay.max()),
                             mp=float(np.mean([(fA < x).mean() for x in a])), bp=float((fA < a.max()).mean())))
    print(z["cid"], len(L), flush=True)
pd.DataFrame(rows).to_pickle("/home/user/q182/q576_sd.pkl"); print("rows", len(rows))
