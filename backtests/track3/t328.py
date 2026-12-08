"""T3-28 (queue Q40): zero-point mass of low-tier players. (a) Calibration on 2026 weeks 3-12 (real actuals): by position
and projection rank tier, real share of players scoring < 2 DK points vs the sim's share of draws < 2. (b) If the sim
under-weights the zero mass, re-draw: for each player in a tier, replace the lowest draws so the sim's share < 2 matches
the real share (draws below their own new quantile set to 0-1.9 uniformly; upper tail unchanged), then k3 + 35% on the
live 400, seeds 7/11/13. Tiers estimated on tune weeks 3-6 only."""
import os, sys, pickle, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import *  # noqa
def tiers(P, M):
    out = {}
    for p_ in ("QB", "RB", "WR", "TE"):
        ids = sorted([i for i in M if P[i]["pos"] == p_ and P[i]["proj"] >= 0.5 and (P[i].get("status") or "").upper() not in ("O", "OUT", "IR")], key=lambda i: -P[i]["proj"])
        for r, i in enumerate(ids): out[i] = (p_, "1-12" if r < 12 else "13-24" if r < 24 else "25-48" if r < 48 else "49+")
    return out
cal = collections.defaultdict(lambda: [0, 0, 0.0])
for W in TUNE + HOLD:
    b, P, M = week(W); tr = tiers(P, M)
    for i, t in tr.items():
        if P[i]["act"] is None: continue
        c = cal[(t, W in TUNE)]; c[0] += 1; c[1] += P[i]["act"] < 2; c[2] += float((np.asarray(M[i]) < 2).mean())
print("tier  tune real<2 / sim<2 (n) | hold real<2 / sim<2 (n)")
keys = sorted({k[0] for k in cal})
for t in keys:
    a, h = cal[(t, True)], cal[(t, False)]
    print(t, f"{a[1]/max(a[0],1):.2f} / {a[2]/max(a[0],1):.2f} ({a[0]}) | {h[1]/max(h[0],1):.2f} / {h[2]/max(h[0],1):.2f} ({h[0]})")
target = {t: cal[(t, True)][1] / max(cal[(t, True)][0], 1) for t in keys}
out = {}
for W in TUNE + HOLD:
    b, P, M = week(W); tr = tiers(P, M); M2 = dict(M); rng = np.random.default_rng(W)
    for i, t in tr.items():
        x = np.asarray(M[i], np.float32).copy(); cur = (x < 2).mean(); tg = target[t]
        if tg > cur + .02:
            o = np.argsort(x); k = int(round(tg * len(x))); x[o[:k]] = np.minimum(x[o[:k]], rng.uniform(0, 1.9, k).astype(np.float32)); M2[i] = x
    for s in SEEDS:
        L = live(W, s, M); A = act(L, P)
        for V, MM in (("c35", M), ("zero", M2)):
            T = tot(L, MM); k3 = T.mean(0) + 3 * T.std(0)
            for N in (150, 50): out[(W, s, N, V)] = grade(W, A[select(L, k3, N)])
    print(W, {V: round(np.mean([out[(W, s, 150, V)][0] for s in SEEDS]), 1) for V in ("c35", "zero")}, flush=True)
pickle.dump(out, open(f"{C}/t328.pkl", "wb")); summary(out, ("c35", "zero"))
