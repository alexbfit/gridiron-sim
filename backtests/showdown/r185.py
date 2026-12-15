"""Round 185 (Q631 part 2): rank near97 u2 by sim win share / (1 + copies) vs live (near97 u1), on REAL outcomes of the 53 real 2024
Showdown contests (r182 setup: props_synthk2_sc30k_2024 players, 3 x 10k draw sets, real fees, merge-and-pay with tie splits).
Candidates = top 4000 near97. Win share = per draw, the lineup's share of first among those 4000 (ties split), averaged over draws.
Copies: oracle = the REAL field count of that exact lineup (upper bound for any copies model); trained = PR 47 production model
(in-sample on 2024, info only); softmax = live T4 field x entries. Arms per n in (20, 150): base, base_u2, ws (win share, u2, no copies),
ws_oracle, ws_trained, ws_soft. Re-draw control: base on set s vs s+1. argv: fm_dir. Output /home/user/r185_rows.pkl."""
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
OUT = "/home/user/r185_rows.pkl"
sys.path.insert(0, os.path.join(sys.argv[1], "jobs")); import field_model
import collections
TOT = {str(r.tag): r.total for r in pickle.load(open("/home/user/q626a_rows.pkl", "rb")).itertuples()}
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


def lkey(l): return set(int(x) for x in l[1:]) | {(-1, int(l[0]))}


def uniq(order, L, n, u):
    keep, sets = [], []
    for j in order:
        s = lkey(L[j])
        if any(len(s - t) < u for t in sets): continue
        keep.append(int(j)); sets.append(s)
        if len(keep) == n: break
    return keep


def slice2k(base_ix, o, L, kc, n, m, u=2):
    keep = list(base_ix[:n - m]); sets = [lkey(L[j]) for j in keep]
    for j in o[kc[o] == 2]:
        if len(keep) == n: break
        s = lkey(L[j])
        if j in keep or any(len(s - t) < u for t in sets): continue
        keep.append(int(j)); sets.append(s)
    return keep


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
    nm2k = {(p["name"]): k for k, p in enumerate(pl)}
    ssk = np.array([nm2k.get(r["name"], -1) for r in ss]); flu = ssk[np.asarray(z["lu"])]; okr = (flu >= 0).all(1)
    key = {(int(l[0]), tuple(sorted(int(x) for x in l[1:]))): j for j, l in enumerate(L)}
    rc = np.zeros(len(L))
    for row in flu[okr]:
        j = key.get((int(row[0]), tuple(sorted(int(x) for x in row[1:]))))
        if j is not None: rc[j] += 1
    sal = sal[keep] if len(sal) != len(L) else sal
    try:
        pft = field_model.lineup_pf([dict(pos=p["pos"], team=p["team"], sal=p["sal"], proj=p["proj"]) for p in pl], L, zz["mean"], sal, field=z["NF"], max_entries=150)
    except Exception as e:
        print("trained fail", e); pft = np.full(len(L), 1 / len(L))
    lg = (zz["mean"] - zz["mean"].max()) / 4.0 - (50000 - sal) / 1000 * .25; pfs = np.exp(lg - lg.max()); pfs /= pfs.sum()
    COP = dict(oracle=rc, trained=pft * (z["NF"] - 1), soft=pfs * (z["NF"] - 1))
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
        cand = o[:4000]; T = replay.lscores(X, L[cand]); mx = T.max(1, keepdims=True); W = (T >= mx - 1e-6); ws = (W / W.sum(1, keepdims=True)).mean(0)
        for n in (20, 150):
            picks[(si, n, "base")] = pick(o, zz, None, n, min_uniq=1)
            picks[(si, n, "base_u2")] = pick(o, zz, None, n, min_uniq=2)
            for nm, sc in (("ws", ws),) + tuple((f"ws_{c}", ws / (1 + COP[c][cand])) for c in ("oracle", "trained", "soft")):
                oo = cand[np.lexsort((-zz["mean"][cand], -sc))]
                picks[(si, n, nm)] = uniq(oo, L, n, 2)
    for (si, n, arm), ix in picks.items():
        a = A[np.asarray(ix)]; pz = mp(a)
        rows.append(dict(cid=z["cid"], rcop=float(rc[np.asarray(ix)].sum()), NF=NF, fee=fee, draw=si, n=n, arm=arm, g10=float(a.max() - fA[min(9, len(fA) - 1)]), top1=int((a >= t1).sum()),
                         win=float(a.max() >= fA[0]), prize=float(pz.sum()), cost=fee * len(a), mp=float(np.mean([(fA < x).mean() for x in a])), bp=float((fA < a.max()).mean())))
    pickle.dump(rows, open(OUT + ".tmp", "wb")); os.replace(OUT + ".tmp", OUT)
    print(z["cid"], NF, len(L), flush=True)

ARMS = ("base", "base_u2", "ws", "ws_oracle", "ws_trained", "ws_soft")
D = pd.DataFrame(rows)
print(f"contests {D.cid.nunique()}")
for n in (20, 150):
  for sub in ("all", "big"):
    d = D[(D.n == n) & ((D.NF >= 5000) | (sub == "all"))]
    print(f"--- n{n} {sub} games: contests {d.cid.nunique()}")
    piv = {m: d.pivot_table(index=["cid", "draw"], columns="arm", values=m) for m in ("bp", "g10", "top1", "prize", "win", "mp", "rcop")}
    cost = d[d.arm == "base"].set_index(["cid", "draw"]).cost
    for arm in ARMS:
        roi = 100 * (piv["prize"][arm].sum() - cost.sum()) / cost.sum()
        line = f"n{n:3} {arm:8} bp {piv['bp'][arm].mean():.3f} g10 {piv['g10'][arm].mean():+6.2f} top1 {piv['top1'][arm].mean():6.2f} win {piv['win'][arm].mean():.3f} prize/ct ${piv['prize'][arm].mean():8.2f} ROI {roi:+6.1f}%"
        if arm != "base":
            for m in ("top1", "prize", "bp"):
                dd = (piv[m][arm] - piv[m]["base"]).groupby("cid").mean()
                worst = dd.drop(dd.idxmax())
                line += f" | d{m} {dd.mean():+.3f} t {dd.mean() / (dd.std() / len(dd) ** .5 + 1e-12):+.1f} (w/o best {worst.mean():+.3f})"
        print(line)
    # re-draw control: base on set s vs base on set s+1
    for m in ("top1", "prize"):
        c = piv[m]["base"].unstack("draw"); dd = ((c[1] - c[0]) + (c[2] - c[1])) / 2
        print(f"n{n:3} re-draw control {m}: base set s+1 minus set s, per-contest mean {dd.mean():+.3f}, sd {dd.std():.3f}, |mean| of contest diffs {dd.abs().mean():.3f}")
    print(f"n{n:3} real copies per entry set: " + ", ".join(f"{a} {piv['rcop'][a].mean():.1f}" for a in ARMS))
    b = piv["bp"]["base"].unstack("draw"); g = piv["g10"]["base"].unstack("draw")
    print(f"n{n:3} re-draw control (base set s vs s+1): bp sd of diff {(b[0] - b[1]).std():.3f}, mean |diff| {np.abs(b[0] - b[1]).mean():.3f}; g10 mean |diff| {np.abs(g[0] - g[1]).mean():.2f}")
