"""Round 63: reserve 15/30% of slots for TE-FLEX candidates (R62 side note). Was Round 62 (queue Q14): classic FLEX position mix. Audit: FLEX = RB if 3 RBs, WR if 4, TE if 2, in (a) our live 150 /
50 (k3 + 35%), (b) real 1st and top-0.1% lineups, (c) the real field. Rule: reserve 30% of slots for RB-FLEX candidates
from the live 400 (k3 order), rest k3 + 35%. Seeds 7/11/13, tune 3-6, hold 8, 10-12."""
import os, sys, json, pickle, collections
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "harness"))
import numpy as np
import lib
C = paths.cache("weekly"); bars = {int(k): v for k, v in json.load(open(f"{C}/bars.json")).items()}; ex = json.load(open(f"{C}/bars_extra.json"))
fields = {W: [bars[W]] + [v for v in ex.values() if v["week"] == W] for W in bars}
def flex(c, P):
    n = collections.Counter(P[i]["pos"] for i in c); return "RB" if n["RB"] == 3 else "WR" if n["WR"] == 4 else "TE" if n["TE"] == 2 else "?"
def sel(cands, k3, N, P, res=0.0):
    cap, used, kept = int(np.ceil(.35 * N)), {}, []
    def add(j):
        kept.append(j)
        for i in cands[j]: used[i] = used.get(i, 0) + 1
    order = np.argsort(-k3)
    if res:
        for j in order:
            if len(kept) >= int(res * N): break
            if flex(cands[j], P) == "TE" and all(used.get(i, 0) < cap for i in cands[j]): add(j)
    for j in order:
        if len(kept) >= N: break
        if j not in kept and all(used.get(i, 0) < cap for i in cands[j]): add(j)
    return kept
aud = collections.defaultdict(collections.Counter); out = {}
for W in (3, 4, 5, 6, 8, 10, 11, 12):
    b7 = pickle.load(open(f"{C}/pool_{W}_7.pkl", "rb")); P, M = b7["players"], b7["matrix"]; X = {i: np.asarray(M[i], float) for i in M}
    fl = lib.field_lineups(W, P, n=20000, top=300)
    for ids, pts, rk in fl:
        aud["field"][flex(ids, P)] += 1
        if rk == 1: aud["first"][flex(ids, P)] += 1
        if pts >= bars[W]["top01"]: aud["top0.1%"][flex(ids, P)] += 1
    for s in (7, 11, 13):
        b = b7 if s == 7 else pickle.load(open(f"{C}/pool_{W}_{s}.pkl", "rb"))
        cands = [tuple(c) for c in b["cands"] if len(c) == 9 and all(i in M for i in c)]
        T = np.stack([sum(X[i] for i in c) for c in cands], 1); k3 = T.mean(0) + 3 * T.std(0); A = np.array([sum(P[i]["act"] or 0 for i in c) for c in cands])
        for c in cands: aud["live 400"][flex(c, P)] += 1
        for N in (150, 50):
            for V, r in (("base", 0), ("te15", .15), ("te30", .3)):
                k = sel(cands, k3, N, P, r)
                if V == "base": [aud[f"ours n{N}"].update([flex(cands[j], P)]) for j in k]
                a = A[k]; out[(W, s, N, V)] = (a.max() - bars[W]["first"], sum(int((a >= f["top01"]).sum()) for f in fields[W]))
    print(W, flush=True)
for k, v in aud.items():
    n = sum(v.values()); print(f"{k:10} n {n:6} " + " ".join(f"{p} {v[p] / n:.2f}" for p in ("RB", "WR", "TE", "?")))
for N in (150, 50):
    for V in ("base", "te15", "te30"):
        r = []
        for lab, ws in (("tune", (3, 4, 5, 6)), ("hold", (8, 10, 11, 12))):
            m = [np.mean([out[(W, s, N, V)][0] for W in ws]) for s in (7, 11, 13)]; t = sum(out[(W, s, N, V)][1] for W in ws for s in (7, 11, 13))
            r.append(f"{lab} {np.mean(m):+.1f}+/-{np.std(m):.1f} top01 {t}")
        print(f"n {N} {V}: " + " | ".join(r))
