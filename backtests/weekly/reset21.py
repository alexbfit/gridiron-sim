"""Round 21: baseline reset. Every pool graded with the builder's real final selection: sort by k3, exposure cap, min-uniq 4
(the live pool already satisfies it from the build). Pools: live 400, sim-optimal 1000, game shock 0.3 (seeds 101, 202),
live + coboom order. Exposure caps 25/35/50% on live. n 150 and 50."""
import os, sys, json, pickle
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
sys.path.insert(0, os.path.join(paths.REPO, "jobs"))
import numpy as np
from scipy.optimize import milp, LinearConstraint, Bounds
import build_lineups as bl
C = paths.cache("weekly"); bars = {int(k): v for k, v in json.load(open(f"{C}/bars.json")).items()}; ex = json.load(open(f"{C}/bars_extra.json"))
fields = {W: [bars[W]] + [v for k, v in ex.items() if v["week"] == W] for W in bars}
rows = {}
def select(Ls, n, capf, uniq=4):
    cap = max(1, int(np.ceil(capf * n))); used, kept, sets = {}, [], []
    for L in Ls:
        if len(kept) >= n: break
        s = set(L["ids"])
        if any(used.get(i, 0) >= cap for i in s) or any(len(s - t) < uniq for t in sets): continue
        kept.append(L); sets.append(s)
        for i in s: used[i] = used.get(i, 0) + 1
    return np.array([L["act"] for L in kept])
for W in (3, 4, 5, 6, 8, 10, 11, 12, 13):
    b = pickle.load(open(f"{C}/pool_{W}_7.pkl", "rb")); P, M = b["players"], b["matrix"]; S0 = 2000
    dr = lambda i: np.asarray(M[i], np.float32) if i in M else np.full(S0, P[i]["proj"], np.float32)
    ids = [i for i in M if (P[i].get("status") or "").upper() not in ("O", "OUT", "IR") and P[i]["salary"] and P[i]["proj"] >= 0.5]
    X = np.stack([dr(i) for i in ids], 1).astype(float); pos = np.array([P[i]["pos"] for i in ids]); sal = np.array([float(P[i]["salary"]) for i in ids])
    games = np.array([P[i]["game"] for i in ids]); ug = {g: j for j, g in enumerate(sorted(set(games)))}; gi = np.array([ug[g] for g in games])
    n_ = len(ids); con = LinearConstraint(np.array([np.ones(n_), sal] + [(pos == p).astype(float) for p in ("QB", "RB", "WR", "TE", "DST")]), [9, 0, 1, 2, 3, 1, 1], [9, 50000, 1, 3, 4, 2, 1])
    def gen(shock, seed, D=1000):
        rng = np.random.default_rng(seed); pool = set()
        for d in range(D):
            v = X[d % S0].copy()
            if shock: v = np.where(pos == "DST", v, v * np.exp(rng.normal(0, shock, len(ug)))[gi])
            r = milp(-v, constraints=con, integrality=np.ones(n_), bounds=Bounds(0, 1)); pool.add(tuple(sorted(ids[k] for k in np.nonzero(r.x > .5)[0])))
        return [list(p) for p in pool]
    byid = {i: dict(P[i], site_player_id=i, game_info=P[i]["game"]) for i in P}; matrix = {i: np.asarray(M[i], np.float32) for i in M}
    def stats(pool):
        out = []
        for c in pool:
            L = bl.lineup_stats(list(c), byid, lambda p: p["proj"], {}, matrix); L["act"] = sum(P[i]["act"] or 0 for i in c); out.append(L)
        return sorted(out, key=lambda L: -L["k3"])
    live = stats(b["cands"]); pools = {"live": live, "live+coboom": bl.coboom_order(list(live), byid, matrix, "k3"),
                                       "sim-optimal": stats(gen(0, 101)), "shock 101": stats(gen(.3, 101)), "shock 202": stats(gen(.3, 202))}
    for pn, Ls in pools.items():
        for capf in ((.25, .35, .5) if pn == "live" else (.35,)):
            for n in (150, 50):
                a = select(Ls, n, capf); rows[(W, f"{pn} cap{int(capf*100)}", n)] = [(a.max() - f["first"], int((a >= f["top01"]).sum()), int((a >= f["first"] - .005).sum()), len(a)) for f in fields[W]]
    print(W, flush=True)
names = sorted({k[1] for k in rows})
for n in (150, 50):
    for nm in names:
        t = [rows[(W, nm, n)][0][0] for W in (3, 4, 5, 6)]; h = [rows[(W, nm, n)][0][0] for W in (8, 10, 11, 12, 13)]; hf = [x for W in (8, 10, 11, 12, 13) for x in rows[(W, nm, n)]]
        print(f"n {n:3} {nm:20} tune {np.mean(t):+6.1f} | hold {' '.join(f'{x:+6.1f}' for x in h)} mean {np.mean(h):+6.1f} | hold fields 1st {sum(x[2] > 0 for x in hf)}/{len(hf)} top-0.1% {sum(x[1] for x in hf)} | kept min {min(x[3] for x in hf)}")
