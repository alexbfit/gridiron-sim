"""Round 42: classic unused salary. Salary used by real 1st-place / top-0.1% entries vs the field, and the live 150."""
import os, sys, json, pickle
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
sys.path.insert(0, os.path.join(paths.REPO, "backtests", "harness")); sys.path.insert(0, os.path.join(paths.REPO, "jobs"))
import numpy as np
from lib import load_week, field_lineups, FIELD_WEEKS
import build_lineups as bl
BANDS = [(50000, 50001), (49500, 50000), (49000, 49500), (0, 49000)]
def band(s): return [float(np.mean((s >= lo) & (s < hi))) for lo, hi in BANDS]
rows = {}
for W in FIELD_WEEKS:
    base, pools, P, M, S, draws = load_week(W)
    F = field_lineups(W, P); sal = np.array([sum(P[i]["salary"] for i in f[0]) for f in F]); rk = np.array([f[2] for f in F]); n = rk.max()
    top = rk <= max(1, round(.001 * n)); first = sal[np.argmin(rk)] if rk.min() == 1 else None
    byid = {i: dict(P[i], site_player_id=i, game_info=P[i]["game"]) for i in P}; matrix = {i: np.asarray(M[i], np.float32) for i in M}
    Ls = []
    for c in base["cands"]:
        c = [i for i in c if i in byid]
        if len(c) == 9: L = bl.lineup_stats(c, byid, lambda p: p["proj"], {}, matrix); Ls.append(L)
    Ls.sort(key=lambda L: -L["k3"]); cap, used, kept = int(np.ceil(.35 * 150)), {}, []
    for L in Ls:
        if len(kept) >= 150: break
        if all(used.get(i, 0) < cap for i in L["ids"]):
            kept.append(L)
            for i in L["ids"]: used[i] = used.get(i, 0) + 1
    ours = np.array([sum(P[i]["salary"] for i in L["ids"]) for L in kept])
    rows[W] = dict(first=first, field=band(sal), top01=band(sal[top]), ours=band(ours), mean_left=(50000 - sal).mean(), top_left=(50000 - sal[top]).mean(), ours_left=(50000 - ours).mean())
    print(f"wk {W:2} 1st sal {first} | left: field {rows[W]['mean_left']:.0f} top0.1% {rows[W]['top_left']:.0f} ours {rows[W]['ours_left']:.0f} | "
          f"bands 50K/49.5/49/<49 field {[round(x * 100) for x in rows[W]['field']]} top {[round(x * 100) for x in rows[W]['top01']]} ours {[round(x * 100) for x in rows[W]['ours']]}", flush=True)
for k in ("field", "top01", "ours"):
    print(k, "avg bands %", [round(np.mean([r[k][b] for r in rows.values()]) * 100, 1) for b in range(4)])
print("1st-place salaries", [r["first"] for r in rows.values()])
