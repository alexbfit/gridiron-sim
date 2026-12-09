"""Q460: anatomy of the worst vs best 2026 weeks for t3x4+8 (T3-153). Per player: (our exposure in the 20 - real field own) x (actual - proj),
averaged over seeds 7/11/13; proj = live stored-matrix mean, actual = DK points (apply_real_points), own = real field %Drafted (standings).
Bad weeks: 4, 12. Good weeks: 8, 11."""
import os, sys, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import *  # noqa
sys.path.insert(0, "/home/user/gridiron-sim/backtests/harness"); import lib as hl
rows = []
for W in (4, 12, 8, 11, 3, 5, 6, 10):
    b, P, M = week(W); own, _ = hl.apply_real_points(W, P)
    expo = {}
    for s in SEEDS:
        try: L = live(W, s, M)
        except FileNotFoundError: continue
        T = tot(L, M); k3 = T.mean(0) + 3 * T.std(0); kept = select(L, k3, 50)
        ent = [L[j] for j in kept[:3]] * 4 + [L[j] for j in kept[3:11]]
        for c in ent:
            for i in c: expo[i] = expo.get(i, 0) + 1 / (20 * len(SEEDS))
    proj = {i: float(np.mean(M[i])) for i in M}
    # player ranks by our proj within position for labels
    for i in set(expo) | {i for i, o in own.items() if o >= 5}:
        if i not in P or i not in proj: continue
        p = P[i]; a = p.get("act") or 0.0; e = expo.get(i, 0.0); o = own.get(i, 0.0) / 100
        rows.append(dict(W=W, name=p["name"], pos=p["pos"], team=p["team"], sal=p.get("salary"), proj=proj[i], act=a, ours=e, own=o,
                         contrib=9 * (e - o) * (a - proj[i]) / 1, status=p.get("status") or ""))
D = pd.DataFrame(rows); D["res"] = D.act - D.proj; D["lev"] = D.ours - D.own
D["chalk"] = D.own >= .20; D["tier"] = pd.cut(D.sal, [0, 4500, 6500, 20000], labels=["cheap", "mid", "stud"])
for W in (4, 12, 8, 11):
    d = D[D.W == W]
    print(f"\n=== wk{W}: sum contrib {d.contrib.sum():+.1f} (lineup pts vs field-average lineup from leverage x residual)")
    print(d.sort_values("contrib").head(5)[["name", "pos", "team", "sal", "ours", "own", "proj", "act", "contrib"]].round(2).to_string(index=False))
    print(d.sort_values("contrib").tail(3)[["name", "pos", "team", "sal", "ours", "own", "proj", "act", "contrib"]].round(2).to_string(index=False))
print("\nBy group: sum contrib per week (bad 4, 12 | good 8, 11 | others 3, 5, 6, 10)")
for g in ("pos", "tier", "chalk"):
    t = D.pivot_table(index=g, columns="W", values="contrib", aggfunc="sum", observed=False).round(1)
    print(t[[4, 12, 8, 11, 3, 5, 6, 10]].to_string())
# over / under exposure split
D["side"] = np.where(D.lev > .02, "over", np.where(D.lev < -.02, "under", "even"))
print(D.pivot_table(index="side", columns="W", values="contrib", aggfunc="sum").round(1)[[4, 12, 8, 11, 3, 5, 6, 10]].to_string())
D["qbteam"] = False
print("\nQB stack teams (our most-used QB's team) per week:")
for W in (4, 12, 8, 11, 3, 5, 6, 10):
    d = D[(D.W == W) & (D.pos == "QB")].sort_values("ours", ascending=False).head(2)
    tm = d.team.tolist(); s = D[(D.W == W) & D.team.isin(tm)]
    print(f"  wk{W}: QBs {list(zip(d.name, d.ours.round(2), d.own.round(2), d.res.round(1)))} | stack-team contrib {s.contrib.sum():+.1f} of {D[D.W==W].contrib.sum():+.1f}")
D.to_pickle("/home/user/q460.pkl")
