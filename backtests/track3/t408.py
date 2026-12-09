"""T3-117 (Q320): shrink rushing-QB means. Rushing QB = 30+ rush yds/g in prior 2026 starts (ps2026w, >= 2 starts with 15+ att).
Fit the shift on weeks 3-8 (actual - proj for rushing QBs with proj >= 12, shrunk by n/(n+20)), apply to the live draws on held-out
weeks 9-13 (additive, rushing QBs only), re-rank the live 400 by k3 + 35%. Gap to 1st, top-5, top-0.1% / top-1% hits."""
import os, sys, csv, collections, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import *  # noqa
R = collections.defaultdict(dict)
for row in csv.DictReader(open(os.path.join(os.path.dirname(C), "ps2026w.csv"))):
    if row["position"] == "QB" and row["season_type"] == "REG": R[row["player_display_name"]][int(row["week"])] = (float(row["rushing_yards"] or 0), float(row["attempts"] or 0))
def rusher(name, W):
    g = [ry for w, (ry, at) in R.get(name, {}).items() if w < W and at >= 15]
    return len(g) >= 2 and np.mean(g) >= 30
fit = []
for W in range(3, 9):
    b, P, M = week(W)
    for i, p in P.items():
        if p["pos"] == "QB" and p.get("act") is not None and (p.get("proj") or 0) >= 12 and rusher(p["name"], W): fit.append(p.get("act_fix", p["act"]) - p["proj"])
sh = float(np.mean(fit)) * len(fit) / (len(fit) + 20); print(f"fit wk 3-8: n {len(fit)}, raw {np.mean(fit):+.2f}, shrunk shift {sh:+.2f}")
out = {}; nr = 0
for W in range(9, 14):
    b, P, M = week(W); rq = {i for i, p in P.items() if p["pos"] == "QB" and rusher(p["name"], W)}; nr += len([i for i in rq if (P[i].get("proj") or 0) >= 12])
    Mf = {i: (np.asarray(x, np.float32) + sh if i in rq else x) for i, x in M.items()}
    for s in SEEDS:
        try: L = live(W, s, M)
        except FileNotFoundError: continue
        A = act(L, P)
        for V, MM in (("live", M), ("shr", Mf)):
            T = tot(L, MM); k3 = T.mean(0) + 3 * T.std(0)
            for N in (150, 50):
                kept = select(L, k3, N)
                for n_, x in ({N: A[kept]} if N == 150 else {50: A[kept], 20: A[kept[0:40:2]]}).items():
                    out[(W, s, n_, V)] = (x.max() - BARS[W]["first"], float(np.sort(x)[-5:].mean()), int((x >= BARS[W]["top01"]).sum()), int((x >= BARS[W]["top1"]).sum()))
print(f"hold wk 9-13: {nr} rushing QBs (proj >= 12) shifted")
for N in (150, 50, 20):
    ks = [(W, s) for (W, s, n_, v) in out if n_ == N and v == "shr"]; r = []
    for k, nm in ((0, "gap"), (1, "top5")):
        d = np.array([out[(W, s, N, "shr")][k] - out[(W, s, N, "live")][k] for W, s in ks]); r.append(f"{nm} {d.mean():+.2f} t {d.mean()/(d.std(ddof=1)/np.sqrt(len(d))+1e-9):+.1f}")
    r.append(f"top.1% {sum(out[(W, s, N, 'shr')][2] for W, s in ks)} vs {sum(out[(W, s, N, 'live')][2] for W, s in ks)}; top1% {sum(out[(W, s, N, 'shr')][3] for W, s in ks)} vs {sum(out[(W, s, N, 'live')][3] for W, s in ks)}")
    print(f"n {N}: " + " | ".join(r) + f" (n {len(ks)})")
