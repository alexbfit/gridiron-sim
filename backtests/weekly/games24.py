"""Round 24a: game concentration of real 1st-place / top-10 lineups vs our live 150 (builder selection: k3, 35% cap).
Biggest-game count, games used, and whether the biggest game was the slate's top game by real fantasy points."""
import os, sys, json, pickle, collections
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
sys.path.insert(0, os.path.join(paths.REPO, "jobs"))
import numpy as np
import lib, build_lineups as bl
C = paths.cache("weekly"); bars = {int(k): v for k, v in json.load(open(f"{C}/bars.json")).items()}
def shape(ps, gpts, topg):
    g = collections.Counter(p["game"] for p in ps); big, k = g.most_common(1)[0]
    return k, len(g), big == topg, gpts.index(big) if big in gpts else 99
agg = collections.defaultdict(list)
for W in sorted(bars):
    b = pickle.load(open(f"{C}/pool_{W}_7.pkl", "rb")); P, M = b["players"], b["matrix"]; bn = lib.byname(P)
    gp = collections.Counter()
    for p in P.values(): gp[p["game"]] += p.get("act") or 0
    gpts = [g for g, _ in gp.most_common()]; topg = gpts[0]
    for r, t in enumerate(bars[W]["top"][:10]):
        ps = [P[bn[x.strip()]] for x in t["lineup"] if x.strip() in bn]
        if len(ps) == 9:
            s = shape(ps, gpts, topg); agg["top10"].append(s)
            if r == 0: agg["1st"].append(s); print(f"wk {W} winner: {s[0]} from biggest game, {s[1]} games, biggest = slate's top game: {s[2]} (rank {s[3] + 1})")
    byid = {i: dict(P[i], site_player_id=i, game_info=P[i]["game"]) for i in P}; matrix = {i: np.asarray(M[i], np.float32) for i in M}
    Ls = sorted([bl.lineup_stats(list(c), byid, lambda p: p["proj"], {}, matrix) for c in b["cands"]], key=lambda L: -L["k3"])
    cap, used, kept = 53, {}, []
    for L in Ls:
        if len(kept) >= 150: break
        if all(used.get(i, 0) < cap for i in L["ids"]):
            kept.append(L)
            for i in L["ids"]: used[i] = used.get(i, 0) + 1
    for L in kept: agg["ours" + (" hold" if W >= 8 else " tune")].append(shape([P[i] for i in L["ids"]], gpts, topg)); agg["ours"].append(agg["ours" + (" hold" if W >= 8 else " tune")][-1])
for k in ("1st", "top10", "ours"):
    v = agg[k]; c = collections.Counter(x[0] for x in v)
    print(f"{k:6} n {len(v):4}: biggest-game count mean {np.mean([x[0] for x in v]):.2f} dist {dict(sorted(c.items()))} | games used {np.mean([x[1] for x in v]):.2f} | biggest game = slate's top real game {np.mean([x[2] for x in v]):.0%}, in top 3 {np.mean([x[3] < 3 for x in v]):.0%}")
