"""RM39 (Q119 salary shape + Q117 audit): real top finishers vs field vs our kept 50, 2026 weeks with fields.
Salary sd of the 9, number of players <= $3,500, top-2 salary share, most players from one game. Uses backtests/weekly/lib."""
import os, sys, collections, numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/weekly")
from lib import *  # noqa
G = collections.defaultdict(list)
def shape(ids, P):
    s = np.array(sorted([P[i]["salary"] for i in ids], reverse=True)); g = collections.Counter(P[i]["game"] for i in ids)
    return dict(sd=s.std(), cheap=int((s <= 3500).sum()), top2=s[:2].sum() / s.sum(), mx=max(g.values()), sal=s.sum())
for W in FIELD_WEEKS:
    try: base, pools, P, M, S, draws = load_week(W)
    except FileNotFoundError: continue
    apply_real_points(W, P); N = BARS[W]["entries"]; ntop = int(N * .01)
    F = field_lineups(W, P, n=4000, seed=7, top=ntop)
    for ids, pts, rk in F:
        x = shape(ids, P); x["week"] = W
        if rk <= 20: G["top20"].append(x)
        if rk <= int(N * .001): G["top0.1%"].append(x)
        (G["top1%"] if rk <= ntop else G["field"]).append(x)
    for ids in pools[7]["kept"]: x = shape(ids, P); x["week"] = W; G["ours kept50"].append(x)
    print(W, flush=True)
print(f"{'group':12} {'n':>6} {'sal sd':>7} {'<=3.5K':>7} {'top2 %':>7} {'salary':>7} | max from 1 game: 4 / 5 / 6+")
for g in ("top20", "top0.1%", "top1%", "field", "ours kept50"):
    v = G[g]; a = lambda k: np.mean([x[k] for x in v])
    print(f"{g:12} {len(v):6d} {a('sd'):7.0f} {a('cheap'):7.2f} {a('top2'):7.3f} {a('sal'):7.0f} | " + " / ".join(f"{np.mean([x['mx'] == k for x in v]):.0%}" for k in (4, 5)) + f" / {np.mean([x['mx'] >= 6 for x in v]):.0%}  (<=3: {np.mean([x['mx'] <= 3 for x in v]):.0%})")
