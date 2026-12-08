"""T3-04 audit (queue Q14 FLEX mix, Q15 DST + own RB, Q18 chalk RB). Groups per week: real top-0.1% entries, a 20K random
sample of the real field, our live 150 (k3 + 35%, seeds 7/11/13). Plus sim vs realized corr(DST, own RB1)."""
import os, sys, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import *  # noqa
from lib import field_lineups, real_table
def prof(L, P, chalk):
    f = collections.Counter(); dr = 0; ch = 0; n = 0
    for ids in L:
        ps = [P[i] for i in ids]; c = collections.Counter(p["pos"] for p in ps)
        fx = "RB" if c["RB"] == 3 else "WR" if c["WR"] == 4 else "TE" if c["TE"] == 2 else "?"; f[fx] += 1
        dst = next(p for p in ps if p["pos"] == "DST"); dr += any(p["pos"] == "RB" and p["team"] == dst["team"] for p in ps)
        ch += any(i in chalk for i in ids); n += 1
    return dict(RB=f["RB"] / n, WR=f["WR"] / n, TE=f["TE"] / n, dst_rb=dr / n, chalkRB=ch / n, n=n)
agg = collections.defaultdict(list); pairs = []
for W in TUNE + HOLD:
    b, P, M = week(W); fl = field_lineups(W, P); t01 = BARS[W]["top01"]
    top = [tuple(x[0]) for x in fl if x[1] >= t01]; rng = np.random.default_rng(1); smp = [tuple(fl[i][0]) for i in rng.choice(len(fl), 20000, replace=False)]
    rbs = sorted([i for i in P if P[i]["pos"] == "RB"], key=lambda i: -P[i]["own"]); chalk = set(rbs[:2])
    ours = []
    for s in SEEDS:
        L = live(W, s, M); T = tot(L, M); ours += [L[j] for j in select(L, T.mean(0) + 3 * T.std(0), 150)]
    row = {g: prof(L, P, chalk) for g, L in (("top01", top), ("field", smp), ("ours", ours))}
    for g, r in row.items(): agg[g].append(r)
    print(W, {g: {k: round(v, 2) for k, v in r.items()} for g, r in row.items()}, flush=True)
    for d in [i for i in P if P[i]["pos"] == "DST"]:
        rb = [i for i in P if P[i]["pos"] == "RB" and P[i]["team"] == P[d]["team"]]
        if not rb or d not in M: continue
        r1 = max(rb, key=lambda i: P[i]["proj"])
        if r1 not in M or P[r1]["proj"] < 6 or P[d]["act"] is None or P[r1]["act"] is None: continue
        pairs.append((np.corrcoef(M[d], M[r1])[0, 1], P[d]["act"] - P[d]["proj"], P[r1]["act"] - P[r1]["proj"]))
for g in ("top01", "field", "ours"):
    print(g, {k: round(np.mean([r[k] for r in agg[g]]), 3) for k in ("RB", "WR", "TE", "dst_rb", "chalkRB")})
a = np.array(pairs); print("DST-own RB1 pairs", len(a), "sim corr", round(a[:, 0].mean(), 3), "realized corr", round(np.corrcoef(a[:, 1], a[:, 2])[0, 1], 3))
