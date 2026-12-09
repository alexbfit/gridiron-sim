"""Round 154 (Q185 + Q184, game theory): Showdown selection by expected SPLIT prize on the 53 real 2024 contests.
Per candidate (top M by near97) and sim draw: rank in a sampled field (t4, -$1K/pt unused) of the contest's size, prize from the
contest's real payout curve, divided by (1 + copies). copies = predicted (pf * NF) or oracle (exact copies in the real field).
Arms: near97 u1 / u2; ev_pred, ev_oracle (top 150 by E[prize/(1+k)]); greedy_pred (Q184: one at a time, each candidate's rank
also counts our own already-picked lineups above it). argv: draw part (all | a | b)."""
import os, sys, collections, pickle
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "showdown"))
import numpy as np
import replay
from select_lab import pick
from near28 import near_multi
import sdload
PART = sys.argv[1]; M = 2500
G = pickle.load(open(os.path.join(paths.cache("showdown"), "props_synthk2_2024.pkl"), "rb")); res = collections.defaultdict(list); cache = {}
def topn_uniq(order, L, n, u=1):
    out, sets = [], []
    for j in order:
        s = set(L[j].tolist()); cpt = L[j, 0]
        if any(len(s - t[0]) < u and (u > 1 or cpt == t[1]) for t in sets): continue
        out.append(int(j)); sets.append((s, cpt))
        if len(out) == n: break
    return out
for z in sdload.load():
    if not z.get("g"): continue
    v = G[z["g"]]; ss = z["ss"]; keepk = [k for k in range(len(v["pl"])) if k in z["map"]]; pidlast = {r["pid"]: i for i, r in enumerate(ss)}
    pl, act, idx = [], [], []
    for k in keepk:
        p = v["pl"][k]; nm = ss[z["map"][k]]["name"]; rows = [i for i, r in enumerate(ss) if r["name"] == nm and r["team"] == ss[z["map"][k]]["team"]]
        sal = min(int(ss[i]["salary"]) for i in rows); ids = [pidlast[ss[i]["pid"]] for i in rows]
        act.append(next((z["act_ss"][i] for i in ids if i in z["act_ss"]), p["act"])); idx.append(ids)
        pl.append(dict(name=p["name"], pos=p["pos"], team=p["team"], sal=sal, csal=int(1.5 * sal), proj=p["proj"]))
    X = v["X"][:, keepk].astype(np.float32); X = X[:1000] if PART == "a" else X[1000:] if PART == "b" else X
    if z["g"] not in cache:
        L, sal = replay.enumerate_lineups(pl, 0); keep = sal >= min(42000, sal.max() - 8000); L, sal = L[keep], sal[keep]
        mu = np.array([p["proj"] for p in pl], np.float32); zz = dict(L=L, sal=sal, mean=1.5 * mu[L[:, 0]] + mu[L[:, 1:]].sum(1))
        lg = (zz["mean"] - zz["mean"].max()) / 4.0 - (50000 - sal) / 1000 * 1.0; pf = np.exp(lg - lg.max()); pf /= pf.sum()
        nr, _ = near_multi(X, L, fracs=(.97,)); o97 = np.lexsort((-zz["mean"], -nr[.97].astype(float))); cache[z["g"]] = (L, zz, pf, o97)
    L, zz, pf, o97 = cache[z["g"]]; NF = z["NF"]; ac = np.array(act, np.float32); A = 1.5 * ac[L[:, 0]] + ac[L[:, 1:]].sum(1)
    pay = np.concatenate([z["pay"], np.zeros(NF + 10)])
    # oracle copies: exact lineup (captain + flex set) in the real field, in our index space
    ss2k = {}
    for j, ids in enumerate(idx):
        for i in ids: ss2k[i] = j
    fl = collections.Counter()
    for row in z["lu"]:
        if all(int(i) in ss2k for i in row): fl[(ss2k[int(row[0])], frozenset(ss2k[int(i)] for i in row[1:]))] += 1
    C = o97[:M]; LC = L[C]; Sc = 1.5 * X[:, LC[:, 0]] + X[:, LC[:, 1:]].sum(2)            # D x M
    rng = np.random.default_rng(7); fs = np.bincount(rng.choice(len(pf), size=NF, p=pf), minlength=len(pf)); fu = np.nonzero(fs)[0]
    Sf = 1.5 * X[:, L[fu, 0]] + X[:, L[fu, 1:]].sum(2)                                      # D x U
    rank = np.empty(Sc.shape, np.int64)
    for d in range(X.shape[0]):
        o = np.argsort(-Sf[d]); cs = np.cumsum(fs[fu][o]); srt = Sf[d][o]
        k = np.searchsorted(-srt, -Sc[d], side="left"); rank[d] = np.where(k > 0, cs[np.maximum(k - 1, 0)], 0)
    kp = pf[C] * NF; ko = np.array([fl.get((int(L[c, 0]), frozenset(L[c, 1:].tolist())), 0) for c in C])
    P0 = pay[np.minimum(rank, len(pay) - 1)]
    ev_p = (P0 / (1 + kp)[None, :]).mean(0); ev_o = (P0 / (1 + ko)[None, :]).mean(0)
    sets = {"near97": pick(o97, zz, None, 150, min_uniq=1), "near97 u2": pick(o97, zz, None, 150, min_uniq=2),
            "ev_pred": [int(C[j]) for j in topn_uniq(np.argsort(-ev_p), LC, 150)], "ev_oracle": [int(C[j]) for j in topn_uniq(np.argsort(-ev_o), LC, 150)],
            "ev_pred u2": [int(C[j]) for j in topn_uniq(np.argsort(-ev_p), LC, 150, 2)]}
    # Q184 greedy: candidate's rank also counts our picked lineups scoring above it on that draw
    picked = []; ours = np.zeros(Sc.shape, np.int32); avail = np.ones(M, bool); sets_g = []
    for it in range(150):
        val = (pay[np.minimum(rank + ours, len(pay) - 1)] / (1 + kp)[None, :]).mean(0); val[~avail] = -1
        j = int(np.argmax(val)); picked.append(int(C[j])); avail[j] = False
        ours += (Sc > Sc[:, j:j + 1]).astype(np.int32) * 0 + (Sc[:, j:j + 1] > Sc).astype(np.int32)
        s = set(LC[j].tolist())
        for jj in np.nonzero(avail)[0]:
            if LC[jj, 0] == LC[j, 0] and set(LC[jj].tolist()) == s: avail[jj] = False
    sets["greedy_pred"] = picked
    fA = z["pts"]; cp = np.concatenate([[0], np.cumsum(pay)])
    for k, p in sets.items():
        Ap = A[np.asarray(p)]; above = np.searchsorted(-fA, -Ap - 0.005, side="right"); tie = np.searchsorted(-fA, -Ap + 0.005, side="right") - above
        prize = (cp[np.minimum(above + tie + 1, len(cp) - 1)] - cp[np.minimum(above, len(cp) - 1)]) / (tie + 1)
        res[k].append(dict(g=z["g"], NF=NF, best=int(above.min()) + 1, top1=int((above < .01 * NF).sum()), top3=int((above < 3).any()), solo3=int(((above < 3) & (tie == 0)).any()), win=int((above == 0).any()), prize=float(prize.sum())))
    print(z["cid"], z["g"], NF, {k: round(res[k][-1]["prize"]) for k in sets}, flush=True)
pickle.dump(dict(res), open(os.path.join(sdload.CACHE, f"r154_{PART}.pkl"), "wb"))
for k, v in res.items():
    print(f"{k:12} prize ${sum(x['prize'] for x in v):9,.0f}  top1% {np.mean([x['top1'] for x in v]):.2f}  top3 {sum(x['top3'] for x in v)}  solo3 {sum(x['solo3'] for x in v)}  wins {sum(x['win'] for x in v)}  best med {np.median([x['best'] for x in v]):.0f}")
