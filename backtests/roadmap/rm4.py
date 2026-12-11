"""RM4: four selection-only ideas from idea-queue.md on the builder's live 400 (seeds 7/11/13, seed-7 matrix, real points).
 c35          : baseline, k3 sort + 35% cap
 us2/us3/us4  : Q26, sort by mean + k * upper semi-deviation sqrt(E[(X-mean)+^2])
 cq80 / cq80p95 / bl_cq : Q22, mean+3sd over the draws where the lineup's QB is above his own p80 / p95 of those draws /
                rank(k3) + rank(cq80)
 br10 / br20  : Q23, after c35 swap the lowest-k3 10% / 20% for the best-k3 unused lineups that each add a 0-exposure player
 gf           : Q21, QB-game floor: lineups stacking game g >= round(P(g is the top fantasy game) * n * 0.8), by k3 order, rest k3
All with the 35% cap. Tune 3-6, hold 8, 10-12."""
import os, sys, json, pickle
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
import numpy as np
from scipy.stats import rankdata
from multiprocessing import Pool
C = paths.cache("weekly"); bars = {int(k): v for k, v in json.load(open(f"{C}/bars.json")).items()}; ex = json.load(open(f"{C}/bars_extra.json"))
fields = {W: [bars[W]] + [v for v in ex.values() if v["week"] == W] for W in bars}
VS = ("c35", "gf0.4", "gf0.6", "gf0.8", "gf1.0", "gf1.2", "gft3") if os.environ.get("GF") else ("c35", "us2", "us3", "us4", "cq80", "cq80p95", "bl_cq", "br10", "br20", "gf0.8")

def greedy(order, cands, N, used=None, kept=None, need=None):
    cap = np.ceil(.35 * N); used = dict(used or {}); kept = list(kept or [])
    for j in order:
        if len(kept) >= (need or N): break
        if j in kept: continue
        if all(used.get(i, 0) < cap for i in cands[j]):
            kept.append(j)
            for i in cands[j]: used[i] = used.get(i, 0) + 1
    return kept, used

def job(arg):
    W, s = arg
    b7 = pickle.load(open(f"{C}/pool_{W}_7.pkl", "rb")); P, M = b7["players"], b7["matrix"]; S = len(next(iter(M.values())))
    dr = lambda i: np.asarray(M[i], float) if i in M else np.full(S, P[i]["proj"])
    b = b7 if s == 7 else pickle.load(open(f"{C}/pool_{W}_{s}.pkl", "rb"))
    cands = [tuple(c) for c in b["cands"] if len(c) == 9]
    T = np.stack([sum(dr(i) for i in c) for c in cands], 1); mu = T.mean(0); k3 = mu + 3 * T.std(0)
    usd = np.sqrt((np.clip(T - mu, 0, None) ** 2).mean(0))
    A = np.array([sum(P[i]["act"] or 0 for i in c) for c in cands])
    qb = [next(i for i in c if P[i]["pos"] == "QB") for c in cands]
    cq, cq95 = np.zeros(len(cands)), np.zeros(len(cands))
    for j, q in enumerate(qb):
        d = dr(q); m = d > np.percentile(d, 80); m = m if m.sum() >= 50 else np.ones(S, bool); x = T[m, j]; cq[j] = x.mean() + 3 * x.std(); cq95[j] = np.percentile(x, 95)
    games = sorted({P[i]["game"] for i in M}); gid = {g: k for k, g in enumerate(games)}
    GT = np.zeros((S, len(games)))
    for i in M: GT[:, gid[P[i]["game"]]] += dr(i)
    pg = np.bincount(GT.argmax(1), minlength=len(games)) / S; qg = np.array([gid[P[q]["game"]] for q in qb])
    keys = {"c35": k3, "us2": mu + 2 * usd, "us3": mu + 3 * usd, "us4": mu + 4 * usd, "cq80": cq, "cq80p95": cq95,
            "bl_cq": -(rankdata(-k3) + rankdata(-cq))}
    res = {}
    for N in (150, 50):
        sel = {}
        for V, key in keys.items(): sel[V], _ = greedy(np.argsort(-key), cands, N)
        o = np.argsort(-k3)
        for V, f in (("br10", .10), ("br20", .20)):
            base = sel["c35"]; keep = base[:len(base) - int(round(f * N))]; used = {}
            for j in keep:
                for i in cands[j]: used[i] = used.get(i, 0) + 1
            kept, used = list(keep), used
            for j in o:
                if len(kept) >= N: break
                if j in kept or not any(used.get(i, 0) == 0 for i in cands[j]): continue
                if all(used.get(i, 0) < np.ceil(.35 * N) for i in cands[j]):
                    kept.append(j)
                    for i in cands[j]: used[i] = used.get(i, 0) + 1
            sel[V], _ = greedy(o, cands, N, used, kept)
        for V in [v for v in VS if v.startswith("gf")]:
            kept, used = [], {}
            for g in np.argsort(-pg)[:3] if V == "gft3" else np.argsort(-pg):
                q = int(round((pg[g] / pg[np.argsort(-pg)[:3]].sum() if V == "gft3" else pg[g]) * N * (0.8 if V == "gft3" else float(V[2:]))))
                if q: kept, used = greedy([j for j in o if qg[j] == g], cands, N, used, kept, need=min(N, len(kept) + q))
            sel[V], _ = greedy(o, cands, N, used, kept)
        for V in VS:
            a = A[sel[V]]; res[(N, V)] = (a.max() - bars[W]["first"], sum(int((a >= f["top01"]).sum()) for f in fields[W]), len(sel[V]))
    return W, s, res

if __name__ == "__main__":
    jobs = [(W, s) for W in (3, 4, 5, 6, 8, 10, 11, 12) for s in (7, 11, 13)]
    with Pool(2) as pool: out = {(W, s): r for W, s, r in pool.map(job, jobs)}
    pickle.dump(out, open(os.path.dirname(os.path.abspath(__file__)) + "/rm4.pkl", "wb"))
    for N in (150, 50):
        for V in VS:
            r = []
            for lab, ws in (("tune", (3, 4, 5, 6)), ("hold", (8, 10, 11, 12))):
                m = [np.mean([out[(W, s)][(N, V)][0] for W in ws]) for s in (7, 11, 13)]; t = sum(out[(W, s)][(N, V)][1] for W in ws for s in (7, 11, 13))
                wb = sum(np.mean([out[(W, s)][(N, V)][0] for s in (7, 11, 13)]) > np.mean([out[(W, s)][(N, "c35")][0] for s in (7, 11, 13)]) + 1e-9 for W in ws)
                r.append(f"{lab} {np.mean(m):+.1f}+/-{np.std(m):.1f} top01 {t:2} wks>base {wb}")
            print(f"n {N:3} {V:8} " + " | ".join(r) + f" | kept min {min(out[k][(N, V)][2] for k in out)}")
