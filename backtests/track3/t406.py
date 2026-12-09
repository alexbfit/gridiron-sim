"""T3-106 (Q330): team-yards re-sim arms (base / yds 225+5.3pts sd62 / ydsm 152+8.5pts / ydsnew = yds + Q203 SDs), 2026 wk 3-13.
(a) calibration: sim mean - DK actual and p90 / p10 exceedance by position x salary tier (proj >= 5);
(b) team pairs: QB-WR1 / WR-WR same team corr; (c) re-rank the live 400 by k3 + 35% per arm (gap / top5 / top-0.1% / top-1%), seeds SEEDS."""
import os, sys, numpy as np, collections, warnings; warnings.filterwarnings("ignore")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import *  # noqa
from rslib import resim
ARMS = sys.argv[1].split(",") if len(sys.argv) > 1 else ["base", "yds", "ydsm", "ydsnew"]
def tier(p): return "hi" if p["salary"] >= 7000 else "mid" if p["salary"] >= 5000 else "lo"
cal = {a: collections.defaultdict(list) for a in ARMS}; out = {}
for W in range(3, 14):
    b, P, M = week(W); Ms = {a: resim(W, a) for a in ARMS}
    if os.environ.get("INJ"):   # Q352: inject the live blend means (multiplicative per player, as build_lineups does)
        Ms = {a: {i: (x * np.float32(np.mean(M[i]) / max(float(np.mean(x)), 1e-6)) if i in M and np.mean(x) > 0 else x) for i, x in MM.items()} for a, MM in Ms.items()}
    for i in M:
        p = P[i]
        if p.get("act") is None or p["pos"] not in ("QB", "RB", "WR", "TE") or (p.get("proj") or 0) < 5 or not all(i in Ms[a] for a in ARMS): continue
        for a in ARMS:
            x = Ms[a][i]; cal[a][(p["pos"], tier(p))].append((x.mean() - p["act"], p["act"] > np.percentile(x, 90), p["act"] < np.percentile(x, 10), x.std(), p["act"] > np.percentile(x, 97)))
    for s in SEEDS:
        try: L = live(W, s, M)
        except FileNotFoundError: continue
        L = [c for c in L if all(i in Ms[a] for a in ARMS for i in c)]; A = act(L, P)
        for a in ARMS:
            T = tot(L, Ms[a]); k3 = T.mean(0) + 3 * T.std(0)
            for N in (150, 50):
                kept = select(L, k3, N)
                for n_, x in ({N: A[kept]} if N == 150 else {50: A[kept], 20: A[kept[0:40:2]], 'p20': np.concatenate([np.repeat(A[kept[:3]], 4), A[kept[3:11]]])}).items():
                    out[(W, s, n_, a)] = (x.max(), float(np.sort(x)[-5:].mean()), int((x >= BARS[W]["top01"]).sum()) if W in BARS else 0, int((x >= BARS[W].get("top1", 1e9)).sum()) if W in BARS else 0)
    print(W, flush=True)
print("bias | p90 exc | p10 below | sd | p97 exc, by arm")
for k in sorted(cal[ARMS[0]]):
    print(f"{k[0]:2} {k[1]:3} n {len(cal[ARMS[0]][k]):3}: " + " || ".join(f"{a} {np.mean([r[0] for r in cal[a][k]]):+5.2f} {np.mean([r[1] for r in cal[a][k]]):.3f} {np.mean([r[2] for r in cal[a][k]]):.3f} {np.mean([r[3] for r in cal[a][k]]):4.1f} {np.mean([r[4] for r in cal[a][k]]):.3f}" for a in ARMS))
for N in (150, 50, 20, 'p20'):   # p20 = live Sunday-20 plan t3x4+8 (PR 10, from 12/13)
    for a in ARMS[1:]:
        ks = [(W, s) for (W, s, n_, v) in out if n_ == N and v == a]; r = []
        for k, nm in ((0, "best"), (1, "top5")):
            d = np.array([out[(W, s, N, a)][k] - out[(W, s, N, ARMS[0])][k] for W, s in ks]); r.append(f"{nm} {d.mean():+.2f} t {d.mean()/(d.std(ddof=1)/np.sqrt(len(d))+1e-9):+.1f}")
        r.append(f"top.1% {sum(out[(W, s, N, a)][2] for W, s in ks)} vs {sum(out[(W, s, N, ARMS[0])][2] for W, s in ks)}; top1% {sum(out[(W, s, N, a)][3] for W, s in ks)} vs {sum(out[(W, s, N, ARMS[0])][3] for W, s in ks)}")
        print(f"n {N} {a} vs {ARMS[0]}: " + " | ".join(r) + f" (n {len(ks)})")
