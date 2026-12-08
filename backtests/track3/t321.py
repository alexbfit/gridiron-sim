"""T3-21 audit (queue Q43): partner rank of QB stacks. For each lineup, the QB's own-team WR/TE ranked by projection
within the team's pass-catchers (1 = top). Groups: real 1st-place lineup, real top-0.1%, 20K field sample, our live 150.
Reports share of stacks that include the #1, share with only #2+ partners, mean partner rank, stacks of 0/1/2/3."""
import os, sys, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import *  # noqa
from lib import field_lineups
def prof(Ls, P, rk):
    r = collections.Counter(); n = 0; mr = []
    for ids in Ls:
        ps = [(i, P[i]) for i in ids]; qb = next(p for i, p in ps if p["pos"] == "QB")
        par = [rk[i] for i, p in ps if p["team"] == qb["team"] and p["pos"] in ("WR", "TE")]
        r[f"stack{min(len(par), 3)}"] += 1; n += 1
        if par: r["has1"] += 1 in par; r["no1"] += 1 not in par; mr += par
    return {k: round(v / n, 3) for k, v in sorted(r.items())} | {"mean_rank": round(np.mean(mr), 2)}
agg = collections.defaultdict(list)
for W in TUNE + HOLD:
    b, P, M = week(W); rk = {}
    for t in {p["team"] for p in P.values()}:
        pc = sorted([i for i in P if P[i]["team"] == t and P[i]["pos"] in ("WR", "TE")], key=lambda i: -P[i]["proj"])
        for k, i in enumerate(pc): rk[i] = k + 1
    fl = field_lineups(W, P); t01 = BARS[W]["top01"]; fl.sort(key=lambda x: -x[1])
    top = [tuple(x[0]) for x in fl if x[1] >= t01]; rng = np.random.default_rng(1); smp = [tuple(fl[i][0]) for i in rng.choice(len(fl), 20000, replace=False)]
    ours = []
    for s in SEEDS:
        L = live(W, s, M); T = tot(L, M); ours += [L[j] for j in select(L, T.mean(0) + 3 * T.std(0), 150)]
    row = {g: prof(L, P, rk) for g, L in (("first", [tuple(fl[0][0])]), ("top01", top), ("field", smp), ("ours", ours))}
    for g, r in row.items(): agg[g].append(r)
    print(W, row, flush=True)
for g in ("first", "top01", "field", "ours"):
    ks = sorted({k for r in agg[g] for k in r}); print(g, {k: round(np.mean([r.get(k, 0) for r in agg[g]]), 3) for k in ks})
