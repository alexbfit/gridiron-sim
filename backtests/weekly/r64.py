"""Round 64: TE in the FLEX (R62: 31% of real top-0.1% lineups, 9% of ours; R23 max-TE-2 near miss). Extras = MILP optimum per draw with builder rules but exactly 2 TEs; reserve 10%/20% of n. Was Round 45 (v2: extras get reserved slots, 10%/20% of n, best k3 first): live 400 + a small share of targeted extra candidates (MILP optimum per sim draw, seed-7 matrix).
A: builder rules but QB + own RB allowed, keep only lineups that use it. B: builder rules + one forced mid-tier (proj rank
10-30 at RB/WR/TE). Extras 40 / 80, then k3 + 35% cap, n 150/50, seeds 7/11/13."""
import os, sys, json, pickle
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
sys.path.insert(0, os.path.join(paths.REPO, "jobs"))
import numpy as np
from scipy.optimize import milp, LinearConstraint, Bounds
import build_lineups as bl
C = paths.cache("weekly"); bars = {int(k): v for k, v in json.load(open(f"{C}/bars.json")).items()}; ex = json.load(open(f"{C}/bars_extra.json"))
fields = {W: [bars[W]] + [v for v in ex.values() if v["week"] == W] for W in bars}
def gen(P, M, variant, want, rng):
    S0 = 2000; ids = [i for i in M if (P[i].get("status") or "").upper() not in ("O", "OUT", "IR") and P[i]["salary"] and P[i]["proj"] >= 0.5]
    X = np.stack([np.asarray(M[i], np.float32) for i in ids], 1).astype(float); n = len(ids)
    pos = np.array([P[i]["pos"] for i in ids]); sal = np.array([float(P[i]["salary"]) for i in ids]); team = np.array([P[i]["team"] for i in ids]); opp = np.array([P[i]["opp"] for i in ids])
    R = [np.ones(n), sal] + [(pos == p).astype(float) for p in ("QB", "RB", "WR", "TE", "DST")]; rl = [9, 0, 1, 2, 3, 1, 1]; rh = [9, 50000, 1, 3, 4, 1, 1]
    if variant == "T": rl[5] = rh[5] = 2
    for q in np.nonzero(pos == "QB")[0]:
        R.append(-2.0 * (np.arange(n) == q) + ((team == team[q]) & np.isin(pos, ["WR", "TE"]))); rl.append(0); rh.append(np.inf)
        R.append(-1.0 * (np.arange(n) == q) + ((team == opp[q]) & (pos != "DST"))); rl.append(0); rh.append(np.inf)
        if variant == "B": R.append(1.0 * ((team == team[q]) & (pos == "RB")) + 3.0 * (np.arange(n) == q)); rl.append(-np.inf); rh.append(3)
    for d in np.nonzero(pos == "DST")[0]:
        R.append(1.0 * ((team == opp[d]) & (pos != "DST")) + 9.0 * (np.arange(n) == d)); rl.append(-np.inf); rh.append(9)
    con = LinearConstraint(np.array(R), rl, rh)
    flex = np.nonzero(np.isin(pos, ["RB", "WR", "TE"]))[0]; rk = flex[np.argsort(-np.array([P[ids[k]]["proj"] for k in flex]))]; mid = rk[9:30]
    out = []; seen = set()
    for d in rng.permutation(S0):
        if len(out) >= want: break
        lb = np.zeros(n)
        if variant == "B": lb[rng.choice(mid)] = 1
        r = milp(-X[d], constraints=con, integrality=np.ones(n), bounds=Bounds(lb, 1))
        if r.x is None: continue
        lu = tuple(sorted(ids[k] for k in np.nonzero(r.x > .5)[0]))
        if lu in seen: continue
        if variant == "A":
            q = next(i for i in lu if P[i]["pos"] == "QB")
            if not any(P[i]["pos"] == "RB" and P[i]["team"] == P[q]["team"] for i in lu): continue
        seen.add(lu); out.append(list(lu))
    return out
out = {}
VARS = [("live", 0)] + [(v, k) for v in ("T",) for k in (40, 80)]
for W in (3, 4, 5, 6, 8, 10, 11, 12):
    b7 = pickle.load(open(f"{C}/pool_{W}_7.pkl", "rb")); P, M = b7["players"], b7["matrix"]
    byid = {i: dict(P[i], site_player_id=i, game_info=P[i]["game"]) for i in P}; matrix = {i: np.asarray(M[i], np.float32) for i in M}
    extra = {v: gen(P, M, v, 80, np.random.default_rng(45)) for v in ("T",)}
    def stats(c):
        L = bl.lineup_stats(c, byid, lambda p: p["proj"], {}, matrix); L["act"] = sum(P[i]["act"] or 0 for i in c); return L
    ext = {v: [stats(c) for c in extra[v]] for v in extra}
    for s in (7, 11, 13):
        b = b7 if s == 7 else pickle.load(open(f"{C}/pool_{W}_{s}.pkl", "rb"))
        live = [stats(c) for c in ([i for i in c if i in byid] for c in b["cands"]) if len(c) == 9]
        for v, k in VARS:
            for n in (150, 50):
                res_n = int(round(n * k / 400))                     # reserved share: 10% or 20% of n
                Ls = sorted(ext[v], key=lambda L: -L["k3"])[:res_n * 3] if k else []
                Ls = [(L, True) for L in Ls] + [(L, False) for L in sorted(live, key=lambda L: -L["k3"])]
                cap, used, kept, nx = int(np.ceil(.35 * n)), {}, [], 0
                for L, isx in Ls:
                    if len(kept) >= n: break
                    if isx and nx >= res_n: continue
                    if isx: nx += 1
                    if all(used.get(i, 0) < cap for i in L["ids"]):
                        kept.append(L)
                        for i in L["ids"]: used[i] = used.get(i, 0) + 1
                a = np.array([L["act"] for L in kept]); out[(W, s, v, k, n)] = (a.max() - bars[W]["first"], sum(int((a >= f["top01"]).sum()) for f in fields[W]))
    print(W, "extras", {v: len(extra[v]) for v in extra}, "best extra act vs 1st", {v: round(max([L["act"] for L in ext[v]], default=0) - bars[W]["first"], 1) for v in ext}, flush=True)
for n in (150, 50):
    for v, k in VARS:
        for lab, ws in (("tune", (3, 4, 5, 6)), ("hold", (8, 10, 11, 12))):
            m = [np.mean([out[(W, s, v, k, n)][0] for W in ws]) for s in (7, 11, 13)]; t = [sum(out[(W, s, v, k, n)][1] for W in ws) for s in (7, 11, 13)]
            print(f"n {n:3} {v}{k:<3} {lab}: gap by seed {' '.join(f'{x:+.1f}' for x in m)} -> {np.mean(m):+.1f} +/- {np.std(m):.1f} | top-0.1% {t}")
