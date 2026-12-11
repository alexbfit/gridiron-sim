"""RM19 (Q64): which bring-back do winners use? For each lineup with a QB stack, the bring-back = players from the QB's
opponent (RB/WR/TE). Label by position and team rank by projection (WR1, WR2, WR3+, TE1, TE2+, RB1, RB2+). Shares among
lineups with >= 1 bring-back, and the share with none: real top-0.1% (top 200 rows), a 30K field sample, and our live 150
(k3 + 35%, seeds 7/11/13). Weeks 3-6, 8, 10-12."""
import os, sys, json, pickle, collections
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/harness")
import paths  # noqa
import numpy as np
import lib
C = paths.cache("weekly")
def sel(key, cands, N):
    cap, used, kept = np.ceil(.35 * N), {}, []
    for j in np.argsort(-key):
        if len(kept) >= N: break
        if all(used.get(i, 0) < cap for i in cands[j]):
            kept.append(j)
            for i in cands[j]: used[i] = used.get(i, 0) + 1
    return kept
agg = {k: collections.Counter() for k in ("top", "field", "ours")}
for W in (3, 4, 5, 6, 8, 10, 11, 12):
    b7 = pickle.load(open(f"{C}/pool_{W}_7.pkl", "rb")); P, M = b7["players"], b7["matrix"]; S = 2000
    rank = {}
    for t in {p["team"] for p in P.values()}:
        for pos in ("RB", "WR", "TE"):
            for r, i in enumerate(sorted([i for i, p in P.items() if p["team"] == t and p["pos"] == pos], key=lambda i: -P[i]["proj"])): rank[i] = f"{pos}{min(r + 1, 3 if pos == 'WR' else 2)}"
    def lab(ids):
        q = [i for i in ids if P[i]["pos"] == "QB"]
        if not q: return None
        opp = P[q[0]]["opp"]; bb = [rank.get(i, "?") for i in ids if P[i]["team"] == opp and P[i]["pos"] in ("RB", "WR", "TE")]
        return ["none"] if not bb else bb
    fl = lib.field_lineups(W, P, n=30000, seed=7, top=200)
    for ids, pts, rk in fl:
        l = lab(ids)
        if l is None: continue
        k = "top" if rk <= 200 else "field"
        for x in l: agg[k][x] += 1 / len(l)
    dr = lambda i: np.asarray(M[i], float) if i in M else np.full(S, P[i]["proj"])
    for s in (7, 11, 13):
        b = b7 if s == 7 else pickle.load(open(f"{C}/pool_{W}_{s}.pkl", "rb")); cands = [tuple(c) for c in b["cands"] if len(c) == 9]
        T = np.stack([sum(dr(i) for i in c) for c in cands], 1)
        for j in sel(T.mean(0) + 3 * T.std(0), cands, 150):
            for x in lab(cands[j]): agg["ours"][x] += 1 / len(lab(cands[j]))
    print(W, "done", flush=True)
keys = ["none", "WR1", "WR2", "WR3", "TE1", "TE2", "RB1", "RB2"]
for k, c in agg.items():
    tot = sum(c.values()); print(f"{k:5} n {tot:8.0f} | " + " ".join(f"{x} {100 * c[x] / tot:4.1f}%" for x in keys))
