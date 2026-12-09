"""RM43: a field model fitted to real Millionaire fields (SaberSim archive via main's ssload; actuals solved from lineup totals).
Vectorised sampler from SaberSim pre-lock ownership (proj_own_mme): QB, DST by own; RB x2, WR x3, TE, FLEX by Gumbel top-k on
log(own) with a log-boost `beta` for WR/TE on the QB's team, `beta2` extra for a second mate, `gamma` for opp RB/WR/TE (bring-back);
lineups under the salary floor `floor` or over 50K are dropped; a share `f` of the field is drawn from a small pool of chalk
lineups (the highest-projection lineups among sampled ones, ~4 copies each) to make duplicates.
Fit (grid) on 2024 big mains (>= 100K entries), check on 2025-26: top-0.1% / 1% / 10% bars, duplicate share (20K subsample),
QB+1 / QB+2 stack, bring-back, salary used, vs the current jobs/contest_sim-like settings (beta only, floor 0.94, f 0)."""
import os, sys, itertools, pickle, numpy as np
B = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, B + "/sabersim"); import ssload
N = 20000
rows = [r for r in ssload.index() if "Main" in r["slate_name"] and int(r["entries"]) >= 100000]
seen = set(); R = []
for r in sorted(rows, key=lambda r: -int(r["entries"])):
    if r["date"] not in seen: seen.add(r["date"]); R.append(r)
season = lambda d: int(d[:4]) if int(d[5:7]) >= 8 else int(d[:4]) - 1
def feats(P, pl, pts, rng):
    n = len(P); sub = rng.choice(n, min(n, N), replace=False) if n > N else np.arange(n); Ps = P[sub]
    key = np.sort(Ps, 1); _, inv, cnt = np.unique(key, axis=0, return_inverse=True, return_counts=True); dup = float((cnt[inv.ravel()] > 1).mean())
    team = np.array([p["team"] for p in pl]); opp = np.array([p["opp"] for p in pl]); pos = np.array([p["pos"].split("/")[0] for p in pl]); sal = np.array([p["sal"] for p in pl])
    qb = Ps[:, 0]; mates = ((team[Ps] == team[qb][:, None]) & np.isin(pos[Ps], ["WR", "TE"])).sum(1); back = ((team[Ps] == opp[qb][:, None]) & np.isin(pos[Ps], ["RB", "WR", "TE"])).sum(1)
    q = np.quantile(pts, [.999, .99, .9])
    return dict(t01=q[0], t1=q[1], t10=q[2], dup=dup, s1=float((mates >= 1).mean()), s2=float((mates >= 2).mean()), back=float((back >= 1).mean()), sal=float(sal[Ps].sum(1).mean()))
def sample(pl, n, beta, beta2, gamma, floor, f, rng):
    pos = np.array([p["pos"].split("/")[0] for p in pl]); own = np.array([p["proj_own_mme"] if p["proj_own_mme"] == p["proj_own_mme"] else 0 for p in pl])
    ok = np.array([p["proj"] == p["proj"] for p in pl]) & (own > 0); own = np.where(ok, np.maximum(own, .05), 0)
    team = np.array([p["team"] for p in pl]); opp = np.array([p["opp"] for p in pl]); sal = np.array([p["sal"] for p in pl], float); proj = np.nan_to_num(np.array([p["proj"] for p in pl], float))
    idx = {k: np.nonzero(ok & (pos == k))[0] for k in ("QB", "RB", "WR", "TE", "DST")}
    out = []; M = int(n * 1.6)
    while sum(len(o) for o in out) < n:
        def pick(k, m): w = own[idx[k]]; return idx[k][rng.choice(len(w), m, p=w / w.sum())]
        qb = pick("QB", M); dst = pick("DST", M)
        flexpool = np.concatenate([idx["RB"], idx["WR"], idx["TE"]]); fp = pos[flexpool]
        lw = np.log(own[flexpool])[None, :].repeat(M, 0)
        same = (team[flexpool][None, :] == team[qb][:, None]) & np.isin(fp, ["WR", "TE"])[None, :]; oppm = team[flexpool][None, :] == opp[qb][:, None]
        g = rng.gumbel(size=lw.shape); base = lw + g
        # pick 1st mate with boost beta, a 2nd with extra beta2: implement as boosted scores
        sc = base + beta * same + gamma * oppm
        L = np.zeros((M, 9), int); L[:, 0] = qb; L[:, 8] = dst; used = np.zeros_like(sc, bool)
        slots = [("RB", 1), ("RB", 2), ("WR", 3), ("WR", 4), ("WR", 5), ("TE", 6)]
        mate_n = np.zeros(M)
        for k, c in slots:
            s = np.where((fp[None, :] == k) & ~used, sc + beta2 * (same & (mate_n[:, None] >= 1)), -np.inf); j = s.argmax(1)
            L[:, c] = flexpool[j]; used[np.arange(M), j] = True; mate_n += same[np.arange(M), j]
        s = np.where(~used, sc - np.log(np.where(fp == "RB", 1, np.where(fp == "WR", 1, 3)))[None, :], -np.inf); j = s.argmax(1); L[:, 7] = flexpool[j]
        S = sal[L].sum(1); keep = (S <= 50000) & (S >= floor * 50000); out.append(L[keep])
    L = np.concatenate(out)[:n]
    if f > 0:
        k = max(1, int(n * f / 4)); cand = L[np.argsort(-proj[L].sum(1))[:k * 3]]; chalk = cand[rng.choice(len(cand), k, replace=False)]
        m = int(n * f); L[rng.choice(n, m, replace=False)] = chalk[rng.integers(0, k, m)]
    return L
def run(params, data, seed=7):
    res = []
    for z, real in data:
        rng = np.random.default_rng(seed); L = sample(z["pl"], N, *params, rng); act = np.nan_to_num(np.array([p["actual"] for p in z["pl"]], float))
        res.append((feats(L, z["pl"], act[L].sum(1), rng), real))
    return res
def loss(res):
    w = dict(t01=1 / 5, t1=1 / 5, dup=1 / .01, s1=1 / .05, s2=1 / .05, back=1 / .05, sal=1 / 300)
    return float(np.mean([sum(((s[k] - r[k]) * w[k]) ** 2 for k in w) for s, r in res]))
TR = None
def _lossg(g): return loss(run(g, TR))
if __name__ == "__main__":
    data = {}
    for r in R:
        z = ssload.field(r); rng = np.random.default_rng(1)
        own_ = {p["pos"].split("/")[0] for p in z["pl"] if p["proj_own_mme"] == p["proj_own_mme"] and p["proj_own_mme"] > 0 and p["proj"] == p["proj"]}
        if not {"QB", "RB", "WR", "TE", "DST"} <= own_: print("skip (no pre-lock own)", r["date"]); continue
        data.setdefault(season(r["date"]), []).append((z, feats(z["P"], z["pl"], z["pts"], rng)))
    print({k: len(v) for k, v in data.items()}, flush=True)
    tr = data[2024]; base = (1.5, 0.0, 0.4, 0.94, 0.0)
    grid = list(itertools.product((1.5, 2.5, 3.5, 5.0), (0.0, 1.0), (0.5, 1.0), (0.98,), (0.03, 0.05)))
    from multiprocessing import Pool
    TR = tr
    if os.path.exists(f"{B}/roadmap/rm43b.pkl"): best = pickle.load(open(f"{B}/roadmap/rm43b.pkl", "rb"))["best"]
    else:
        with Pool(3) as pool: ls = pool.map(_lossg, grid)
        best = sorted(zip(ls, grid))[:5]
    pickle.dump(dict(best=best), open(f"{B}/roadmap/rm43b.pkl", "wb"))
    print("best on 2024:", [(round(l, 2), g) for l, g in best], flush=True)
    for lab, prm in (("base", base), ("fit", best[0][1])):
        for y in (2024, 2025, 2026):
            res = run(prm, data[y]); d = {k: np.mean([s[k] - r[k] for s, r in res]) for k in res[0][0]}
            print(f"{lab:4} {y} loss {loss(res):7.2f} | " + " ".join(f"{k} {d[k]:+.3f}" if k in ('dup', 's1', 's2', 'back') else f"{k} {d[k]:+.1f}" for k in d), flush=True)
    print("real means:", {y: {k: round(float(np.mean([r[k] for _, r in data[y]])), 3) for k in data[y][0][1]} for y in data})
    pickle.dump(dict(best=best), open(f"{B}/roadmap/rm43b.pkl", "wb"))
