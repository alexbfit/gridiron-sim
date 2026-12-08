"""T3-14 audit (queue Q12): second mini-stack outside the main game. For real top-0.1%, a 20K field sample and our live
150 (3 seeds): players in the QB's game (distribution), and share with a same-game pair of non-DST skill players outside
the QB's game (any pair / same-team pass-catcher pair / cross-team pair)."""
import os, sys, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import *  # noqa
from lib import field_lineups
def prof(Ls, P):
    r = collections.Counter(); n = 0; ing = []
    for ids in Ls:
        ps = [P[i] for i in ids]; qb = next(p for p in ps if p["pos"] == "QB"); ing.append(sum(p["game"] == qb["game"] for p in ps))
        oth = [p for p in ps if p["game"] != qb["game"] and p["pos"] in ("RB", "WR", "TE")]
        g = collections.defaultdict(list)
        for p in oth: g[p["game"]].append(p)
        pairs = [v for v in g.values() if len(v) >= 2]
        r["any"] += bool(pairs); r["same"] += any(sum(1 for p in v if p["team"] == t and p["pos"] in ("WR", "TE")) >= 2 for v in pairs for t in {p["team"] for p in v})
        r["cross"] += any(len({p["team"] for p in v}) == 2 for v in pairs); n += 1
    return {k: v / n for k, v in r.items()} | {"in_game": np.mean(ing)}
agg = collections.defaultdict(list)
for W in TUNE + HOLD:
    b, P, M = week(W); fl = field_lineups(W, P); t01 = BARS[W]["top01"]
    top = [tuple(x[0]) for x in fl if x[1] >= t01]; rng = np.random.default_rng(1); smp = [tuple(fl[i][0]) for i in rng.choice(len(fl), 20000, replace=False)]
    ours = []
    for s in SEEDS:
        L = live(W, s, M); T = tot(L, M); ours += [L[j] for j in select(L, T.mean(0) + 3 * T.std(0), 150)]
    row = {g: prof(L, P) for g, L in (("top01", top), ("field", smp), ("ours", ours))}
    for g, r in row.items(): agg[g].append(r)
    print(W, {g: {k: round(v, 2) for k, v in r.items()} for g, r in row.items()}, flush=True)
for g in ("top01", "field", "ours"): print(g, {k: round(np.mean([r[k] for r in agg[g]]), 3) for k in ("any", "same", "cross", "in_game")})
