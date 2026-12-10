"""Q600 (info only): is any selector better than random at catching the watch pool's near-winners on real 2026 big PA boards?
Same 9 Sundays / pools / live10k_asof halves as q598. Arms (20 distinct each): k3 (kept-50 order, max-exp .35, min-uniq 3, top 20),
q4 (that order, max 4 per QB), g1.0 (greedy cover, t = mean over draws of the pool max, ties by k3), vs 1,000 random 20s from the
pool's top 100 / 200 / 400 by sim mean, and a QB-stratified random 20 from the top 200 (QBs cycled in mean order, a random
lineup each). Metrics per Sunday: any top-0.1% lineup, any top-100, best rank, contains the pool's best lineup.
Totals over Sundays; each selector's percentile in the random baselines. Halves A/B = selection draws (re-draw control)."""
import gzip, json
import numpy as np
WK = {4: 196151358, 5: 196403753, 7: 196905288, 8: 197220774, 9: 197411850, 10: 197645150, 11: 197882011, 12: 198107821, 13: 198386145}
NR = 1000; rng = np.random.default_rng(600)
tot = {}
def add(key, r, vals):
    a = tot.setdefault(key, np.zeros((r, 4))); a += vals
for half in ("A", "B"):
    for w, cid in WK.items():
        pool = json.load(open(f"data/pools/DK-2026-{w:02d}-main.json")); Ls = [L for L in pool["lineups"] if L.get("pts") is not None]
        z = json.load(gzip.open(f"/home/user/q598/sim_{w:02d}.json.gz")); M = {str(p): np.asarray(s, np.float32) for p, s in zip(z["players"], z["scores"])}
        nd = len(next(iter(M.values()))); P = pool["players"]; sl = slice(0, nd // 2) if half == "A" else slice(nd // 2, nd)
        T = np.stack([sum(M[i][sl] if i in M else np.full(nd // 2, P[i]["proj"], np.float32) for i in L["ids"]) for L in Ls], 1)
        act = np.array([L["pts"] for L in Ls], float); qb = [next(i for i in L["ids"] if P[i]["pos"] == "QB") for L in Ls]
        f = np.sort([x["points"] for x in json.load(gzip.open(f"/home/user/sslb/leaderboards/nfl/contest_{cid}.json.gz"))["lineups"]])[::-1]
        t01, t100 = f[max(0, int(.001 * len(f)) - 1)], f[99]; pbest = int(np.argmax(act))
        def met(ix):
            ix = np.asarray(ix); a = act[ix]; return np.array([float((a >= t01).any()), float((a >= t100).any()), float((f > a.max()).sum() + 1), float(pbest in set(ix.tolist()))])
        mu = T.mean(0); k3 = mu + 3 * T.std(0); order = np.argsort(-k3); cap = int(np.ceil(.35 * 50)); used, R, sets = {}, [], []
        for j in order:
            ids = Ls[j]["ids"]; s = set(ids)
            if any(used.get(i, 0) >= cap for i in ids) or any(len(s - t) < 3 for t in sets): continue
            R.append(j); sets.append(s)
            for i in ids: used[i] = used.get(i, 0) + 1
            if len(R) == 50: break
        qc, q4 = {}, []
        for j in R:
            if qc.get(qb[j], 0) < 4: q4.append(j); qc[qb[j]] = qc.get(qb[j], 0) + 1
            if len(q4) == 20: break
        H = T >= T.max(1).mean(); cov = np.zeros(H.shape[0], bool); g = []
        for _ in range(20):
            sc = (H & ~cov[:, None]).sum(0) + 1e-6 * (k3 - k3.min()) / (np.ptp(k3) + 1e-9); sc = sc.astype(float); sc[g] = -1
            j = int(np.argmax(sc)); g.append(j); cov |= H[:, j]
        for nm, ix in (("k3", R[:20]), ("q4", q4), ("g1.0", g)): add((half, nm), 1, met(ix))
        om = np.argsort(-mu)
        for N in (100, 200, 400):
            add((half, f"rand top{N}"), NR, np.stack([met(rng.choice(om[:N], 20, replace=False)) for _ in range(NR)]))
        top = om[:200]; byq = {}
        for j in top: byq.setdefault(qb[j], []).append(j)
        qs = sorted(byq, key=lambda q: -max(mu[j] for j in byq[q]))
        def strat():
            out, k = [], 0
            while len(out) < 20:
                q = qs[k % len(qs)]; c = [j for j in byq[q] if j not in out]
                if c: out.append(int(rng.choice(c)))
                k += 1
            return out
        add((half, "qbstrat top200"), NR, np.stack([met(strat()) for _ in range(NR)]))
        print(half, "wk", w, "pool best rank", int((f > act.max()).sum() + 1), flush=True)
nS = len(WK)
for half in ("A", "B"):
    print(f"\n== half {half} (selection draws), totals over {nS} Sundays: top-0.1% Sundays | top-100 Sundays | mean best rank | pool-best caught")
    for k, v in tot.items():
        if k[0] != half: continue
        if v.shape[0] == 1:
            s = v[0]; line = f"  {k[1]:15} {s[0]:3.0f} | {s[1]:3.0f} | {s[2] / nS:9.0f} | {s[3]:3.0f}   pct vs random:"
            for rk in ("rand top100", "rand top200", "rand top400", "qbstrat top200"):
                rv = tot[(half, rk)]; line += f"  {rk}: t01 {np.mean(rv[:, 0] < s[0]) + .5 * np.mean(rv[:, 0] == s[0]):.2f} t100 {np.mean(rv[:, 1] < s[1]) + .5 * np.mean(rv[:, 1] == s[1]):.2f} rank {np.mean(rv[:, 2] > s[2]):.2f}"
            print(line)
        else:
            print(f"  {k[1]:15} mean {v[:, 0].mean():.2f} | {v[:, 1].mean():.2f} | {v[:, 2].mean() / nS:9.0f} | {v[:, 3].mean():.2f}   (90% range t100 {np.percentile(v[:, 1], 5):.0f}-{np.percentile(v[:, 1], 95):.0f})")
