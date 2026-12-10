"""Q598 (info only): PA copy depth in real top-end DOLLARS on 2026 wk 4-13 big PA boards.
Candidates: the stored watch pool (data/pools/DK-2026-WW-main.json, ~1,000 lineups with real points 'pts').
Selection: k3 = mean + 3 sd on track 3's as-of 10k re-sim (backtests/packed/resim/live10k_asof, branch dc3taf) split into two
5k draw halves (A = selection, B = re-draw control); kept 50 under max-exp .35 and min-uniq 3 in k3 order (live-style).
Plans of 20 from the ranked list R: distinct R1-20, t3x4+8, t2x6+8, t1x8+12, t5x2+10.
Scoring: the real big PA board for that Sunday (SaberSim lb archive, real payouts), our entries merged in, tie-split prize.
Metrics per Sunday: top-end $ (sum of prizes of entries paying $500+), P(any $1K+), P(any $5K+), top-0.1% count, total prize.
Bootstrap over Sundays, with and without the best Sunday per plan. argv: none."""
import gzip, json, sys
import numpy as np, pandas as pd
WK = {4: 196151358, 5: 196403753, 6: 196653903, 7: 196905288, 8: 197220774, 9: 197411850, 10: 197645150, 11: 197882011, 12: 198107821, 13: 198386145}
PLANS = {"distinct": lambda R: R[:20], "t3x4+8": lambda R: R[:3] * 4 + R[3:11], "t2x6+8": lambda R: R[:2] * 6 + R[2:10],
         "t1x8+12": lambda R: R[:1] * 8 + R[1:13], "t5x2+10": lambda R: R[:5] * 2 + R[5:15]}
rows = []
for w, cid in WK.items():
    import os
    if not os.path.exists(f"/home/user/sslb/leaderboards/nfl/contest_{cid}.json.gz"): print("wk", w, "board missing, skipped"); continue
    pool = json.load(open(f"data/pools/DK-2026-{w:02d}-main.json")); Ls = [L for L in pool["lineups"] if L.get("pts") is not None]
    z = json.load(gzip.open(f"/home/user/q598/sim_{w:02d}.json.gz")); M = {str(p): np.asarray(s, np.float32) for p, s in zip(z["players"], z["scores"])}
    nd = len(next(iter(M.values()))); P = pool["players"]
    T = np.stack([sum(M[i] if i in M else np.full(nd, P[i]["proj"], np.float32) for i in L["ids"]) for L in Ls], 1)
    act = np.array([L["pts"] for L in Ls], float)
    b = json.load(gzip.open(f"/home/user/sslb/leaderboards/nfl/contest_{cid}.json.gz"))["lineups"]
    fA = np.array([x["points"] for x in b], float); pay = np.array([x["payout"] or 0 for x in b], float)
    o = np.argsort(-fA); fA, pay = fA[o], np.sort(pay)[::-1]; NF = len(fA); t01 = fA[max(0, int(.001 * NF) - 1)]

    def prizes(ours):
        allp = np.sort(np.concatenate([fA, ours]))[::-1]; pp = np.concatenate([pay, np.zeros(len(ours) + 5)]); cp = np.concatenate([[0], np.cumsum(pp)])
        above = np.searchsorted(-allp, -ours - .005, side="left"); tie = np.searchsorted(-allp, -ours + .005, side="right") - above
        return (cp[above + tie] - cp[above]) / tie
    for half, sl in (("A", slice(0, nd // 2)), ("B", slice(nd // 2, nd))):
        Th = T[sl]; k3 = Th.mean(0) + 3 * Th.std(0); order = np.argsort(-k3); cap = int(np.ceil(.35 * 50)); used, R, sets = {}, [], []
        for j in order:
            ids = Ls[j]["ids"]; s = set(ids)
            if any(used.get(i, 0) >= cap for i in ids) or any(len(s - t) < 3 for t in sets): continue
            R.append(j); sets.append(s)
            for i in ids: used[i] = used.get(i, 0) + 1
            if len(R) == 50: break
        for plan, f in PLANS.items():
            ix = f(R); a = act[ix]; pz = prizes(a)
            rows.append(dict(wk=w, half=half, plan=plan, NF=NF, te=float(pz[pz >= 500].sum()), p1k=float((pz >= 1000).any()), p5k=float((pz >= 5000).any()),
                             c01=int((a >= t01).sum()), prize=float(pz.sum()), maxp=float(pz.max()), best=float(a.max()), first=fA[0]))
    print("wk", w, "NF", NF, "1st", fA[0], "pool", len(Ls), flush=True)
D = pd.DataFrame(rows); D.to_pickle("/home/user/q598/rows.pkl")
rng = np.random.default_rng(598)
def boot(v, B=4000):
    v = np.asarray(v); m = np.array([v[rng.integers(0, len(v), len(v))].mean() for _ in range(B)]); return np.percentile(m, 5), np.percentile(m, 95)
A = D[D.half == "A"]
print("\nper Sunday (selection half A); te = $ from entries paying $500+")
print(A.groupby("plan")[["te", "p1k", "p5k", "c01", "prize", "maxp"]].mean().round(3).to_string())
print("\nweek x plan top-end $ (A):"); print(A.pivot_table(index="wk", columns="plan", values="te").round(0).to_string())
print("\nweek x plan top-0.1% count (A):"); print(A.pivot_table(index="wk", columns="plan", values="c01").to_string())
for m in ("te", "c01", "prize"):
    p = A.pivot_table(index="wk", columns="plan", values=m)
    for pl in PLANS:
        if pl == "distinct": continue
        dd = p[pl] - p["distinct"]; lo, hi = boot(dd); dw = dd.drop(dd.idxmax())
        print(f"{m:6} {pl:8} - distinct {dd.mean():+9.2f} [{lo:+9.2f},{hi:+9.2f}]  w/o best Sunday {dw.mean():+9.2f}")
Bh = D[D.half == "B"].set_index(["wk", "plan"]); Ah = A.set_index(["wk", "plan"])
for m in ("te", "c01", "prize"):
    print(f"re-draw control {m}: mean |A-B| per Sunday-plan {np.abs(Ah[m] - Bh[m]).mean():.2f}")
