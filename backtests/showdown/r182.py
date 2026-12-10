"""Round 182 (Q562): roadmap's g1.0 cover select for Showdown at 3 and 150 entries, on REAL outcomes of the 53 real 2024 Showdown
contests (SaberSim archive fields, real fees and tie-split payouts; 1-12K entries). Setup as roadmap Q556 (q556_sd.py): players and
props means from props_synthk2_sc; draws = 3 independent 10k sets (the three 10k slices of props_synthk2_sc30k_2024, same build,
one RNG stream); near97 order per set; g1.0 = greedy cover over the top 4000 near97 lineups, each pick adds the most uncovered draws
with total >= t, t = E[max over those 4000 per draw].
Arms per n in (3, 150): base (near97 u1: the live rule; contests here are < 10K so rule (d) = no copies cap), base_u2, g1.0, g1.0u2.
Re-draw control: base picked on set s scored against base picked on set s+1 (same arm, other draws) gives the noise scale.
Metrics (real): bp best pct, g10 best - real 10th, top1 picks in the real top 1%, win, prize (merge-and-pay, tie split), mean pct.
argv: none. Output /home/user/r182_rows.pkl, summary printed."""
import os, sys, csv, pickle
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "sabersim"))
import numpy as np, pandas as pd
import replay
from select_lab import pick
from near28 import near_multi
import sdload
FEE = {r["contest_id"]: float(r["entry_fee"]) for r in csv.DictReader(open("/home/user/sslb/contests_index.csv"))}
G30 = pickle.load(open(os.path.join(paths.cache("showdown"), "props_synthk2_sc30k_2024.pkl"), "rb"))
OUT = "/home/user/r182_rows.pkl"
done = pickle.load(open(OUT, "rb")) if os.path.exists(OUT) else []
seen = {r["cid"] for r in done}; rows = list(done)


def greedy(H, n, L, u=0):
    cov = np.zeros(H.shape[0], bool); out, sets = [], []; alive = np.ones(H.shape[1], bool)
    for _ in range(n):
        g = (H & ~cov[:, None]).sum(0) - np.arange(H.shape[1]) * 1e-6; g = g.astype(float); g[~alive] = -np.inf
        while True:
            j = int(np.argmax(g))
            if not np.isfinite(g[j]): return out
            s = set(int(x) for x in L[j, 1:]) | {(-1, int(L[j, 0]))}
            if u and any(len(s - t) < u for t in sets): g[j] = -np.inf; alive[j] = False; continue
            break
        out.append(j); sets.append(s); alive[j] = False; cov |= H[:, j]
    return out


Z = [z for z in sdload.load() if z.get("g") and z["g"] in G30]
for z in Z:
    if z["cid"] in seen: continue
    G0 = G30[z["g"]]; ss = z["ss"]; pidlast = {}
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
    picks = {}
    for si in range(3):
        X = G0["X"][si * 10000:(si + 1) * 10000][:, keepk]; X = X * (mu / np.maximum(X.mean(0), 0.1))[None, :]
        nr, _ = near_multi(X, L, fracs=(.97,)); o = np.lexsort((-zz["mean"], -nr[.97].astype(float)))
        cand = o[:4000]; T = replay.lscores(X, L[cand]); H = T >= T.max(1).mean()
        for n in (3, 150):
            picks[(si, n, "base")] = pick(o, zz, None, n, min_uniq=1)
            picks[(si, n, "base_u2")] = pick(o, zz, None, n, min_uniq=2)
            picks[(si, n, "g1.0")] = [int(cand[j]) for j in greedy(H, n, L[cand])]
            picks[(si, n, "g1.0u2")] = [int(cand[j]) for j in greedy(H, n, L[cand], u=2)]
    for (si, n, arm), ix in picks.items():
        a = A[np.asarray(ix)]; pz = mp(a)
        rows.append(dict(cid=z["cid"], NF=NF, fee=fee, draw=si, n=n, arm=arm, g10=float(a.max() - fA[min(9, len(fA) - 1)]), top1=int((a >= t1).sum()),
                         win=float(a.max() >= fA[0]), prize=float(pz.sum()), cost=fee * len(a), mp=float(np.mean([(fA < x).mean() for x in a])), bp=float((fA < a.max()).mean())))
    pickle.dump(rows, open(OUT + ".tmp", "wb")); os.replace(OUT + ".tmp", OUT)
    print(z["cid"], NF, len(L), flush=True)

D = pd.DataFrame(rows)
print(f"contests {D.cid.nunique()}")
for n in (3, 150):
    d = D[D.n == n]
    piv = {m: d.pivot_table(index=["cid", "draw"], columns="arm", values=m) for m in ("bp", "g10", "top1", "prize", "win", "mp")}
    cost = d[d.arm == "base"].set_index(["cid", "draw"]).cost
    for arm in ("base", "base_u2", "g1.0", "g1.0u2"):
        roi = 100 * (piv["prize"][arm].sum() - cost.sum()) / cost.sum()
        line = f"n{n:3} {arm:8} bp {piv['bp'][arm].mean():.3f} g10 {piv['g10'][arm].mean():+6.2f} top1 {piv['top1'][arm].mean():6.2f} win {piv['win'][arm].mean():.3f} prize/ct ${piv['prize'][arm].mean():8.2f} ROI {roi:+6.1f}%"
        if arm != "base":
            for m in ("bp", "g10", "prize"):
                dd = (piv[m][arm] - piv[m]["base"]).groupby("cid").mean()
                worst = dd.drop(dd.idxmax())
                line += f" | d{m} {dd.mean():+.3f} t {dd.mean() / (dd.std() / len(dd) ** .5 + 1e-12):+.1f} (w/o best {worst.mean():+.3f})"
        print(line)
    # re-draw control: base on set s vs base on set s+1
    b = piv["bp"]["base"].unstack("draw"); g = piv["g10"]["base"].unstack("draw")
    print(f"n{n:3} re-draw control (base set s vs s+1): bp sd of diff {(b[0] - b[1]).std():.3f}, mean |diff| {np.abs(b[0] - b[1]).mean():.3f}; g10 mean |diff| {np.abs(g[0] - g[1]).mean():.2f}")
