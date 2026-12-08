"""Round 14a: where the classic points gap comes from. Live 400 pool, k3 order, min-uniq 3, 150 entries. For each hold
week: best-of-150 vs the 1st-place lineup, gap by position, and the winner's players split by how close we came to them."""
import os, sys, json, pickle, collections
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
import numpy as np
import lib
C = paths.cache("weekly")
bars = {int(k): v for k, v in json.load(open(f"{C}/bars.json")).items()}
tot = collections.Counter(); cls_pts = collections.Counter(); cls_n = collections.Counter(); rows = []
for W in (8, 10, 11, 12, 13):
    b = pickle.load(open(f"{C}/pool_{W}_7.pkl", "rb")); P, M = b["players"], b["matrix"]; pool = b["cands"]
    dr = lambda i: np.asarray(M[i], np.float32) if i in M else np.full(2000, P[i]["proj"], np.float32)
    A = np.array([sum(P[i]["act"] or 0 for i in lu) for lu in pool]); T = np.stack([sum(dr(i) for i in lu) for lu in pool], 1)
    k3 = T.mean(0) + 3 * T.std(0); picks, sets = [], []
    for j in np.argsort(-k3):
        s = set(pool[j])
        if any(len(s - t) < 3 for t in sets): continue
        picks.append(j); sets.append(s)
        if len(picks) >= 150: break
    best = pool[max(picks, key=lambda j: A[j])]; in150 = set().union(*[set(pool[j]) for j in picks]); in400 = set().union(*[set(l) for l in pool])
    expo = collections.Counter(i for j in picks for i in pool[j])
    bn = lib.byname(P); win = [bn.get(n.strip()) for n in bars[W]["top"][0]["lineup"]]
    gp = collections.Counter()
    for i in win:
        if i is None: continue
        gp[P[i]["pos"]] += P[i]["act"] or 0
        c = "in our best" if i in best else "in 150 (other combos)" if i in in150 else "in 400 pool only" if i in in400 else "never in pool"
        cls_pts[c] += P[i]["act"] or 0; cls_n[c] += 1
        rows.append((W, P[i]["name"], P[i]["pos"], round(P[i]["act"] or 0, 1), round(P[i]["proj"], 1), c, expo[i]))
    for i in best: gp[P[i]["pos"]] -= P[i]["act"] or 0
    gap = bars[W]["first"] - A[picks].max(); tot.update(gp)
    print(f"wk {W}: 1st {bars[W]['first']:.1f} best-of-150 {A[picks].max():.1f} gap {gap:.1f} | by pos " + " ".join(f"{k} {v:+.1f}" for k, v in sorted(gp.items())), flush=True)
print("\nTotal gap by position (winner minus our best, 5 weeks):", " ".join(f"{k} {v:+.1f}" for k, v in sorted(tot.items())))
print("Winner's players:", " | ".join(f"{c}: {cls_n[c]} players, {cls_pts[c]:.0f} pts" for c in cls_n))
for r in rows: print(*r, sep="\t")
# Ceiling of the parts: hindsight-best legal lineup using only players that appear somewhere in our 150
from scipy.optimize import milp, LinearConstraint, Bounds
for W in (8, 10, 11, 12, 13):
    b = pickle.load(open(f"{C}/pool_{W}_7.pkl", "rb")); P, M = b["players"], b["matrix"]; pool = b["cands"]
    dr = lambda i: np.asarray(M[i], np.float32) if i in M else np.full(2000, P[i]["proj"], np.float32)
    T = np.stack([sum(dr(i) for i in lu) for lu in pool], 1); k3 = T.mean(0) + 3 * T.std(0); picks, sets = [], []
    for j in np.argsort(-k3):
        s = set(pool[j])
        if any(len(s - t) < 3 for t in sets): continue
        picks.append(j); sets.append(s)
        if len(picks) >= 150: break
    for lab, U in (("150 parts", set().union(*[set(pool[j]) for j in picks])), ("400 parts", set().union(*[set(l) for l in pool]))):
        ids = sorted(U); pos = np.array([P[i]["pos"] for i in ids]); sal = np.array([float(P[i]["salary"]) for i in ids]); v = np.array([P[i]["act"] or 0 for i in ids], float)
        n = len(ids); con = LinearConstraint(np.array([np.ones(n), sal] + [(pos == p).astype(float) for p in ("QB", "RB", "WR", "TE", "DST")]), [9, 0, 1, 2, 3, 1, 1], [9, 50000, 1, 3, 4, 2, 1])
        r = milp(-v, constraints=con, integrality=np.ones(n), bounds=Bounds(0, 1))
        print(f"wk {W} {lab}: {n} players, hindsight best {-r.fun:.1f} vs 1st {bars[W]['first']:.1f}")
