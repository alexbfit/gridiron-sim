"""Round 69: prize EV of q24 (max 1 captain per 6-player set) vs near97 u1, copies cap none / 5, sampled field N. Was Round 58 (argv: map half NFIELD): contest-size tradeoff (Alex roadmap idea 2). Same as R47 but the field size and payout curve scale with NFIELD; uniqueness levels = model-copies cap None/10/3/1, ranking near97 vs top projection (mean). Prize EV per $3,000 of fees.
Was Round 47: prize EV vs a sampled calibrated field (T4, salary penalty 1.0, N 50,000) on the synthetic games, near97 u1 with salary ceilings and model-copies cap5. Was Round 40b: near97 u1 with salary ceilings on the synthetic games (from synth28). Round 28 synthetic halves (argv: map, half 0|1): near97 u1 vs p99 u1 on 1,000 of the 2,000 draws. Was round 14b: near97 u1 with a per-captain cap (none/25/40), classic- and projection-order salary maps.
Was round 13a: re-check the "spend within $1K" filter with a different synthetic salary map
(ladder assigned by projection order, not classic salary), at min-uniq 1 and 2. 150 entries."""
import os, sys, json, pickle, collections
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import replay, rules as R
from select_lab import pick
from synth import LADDER
T3 = json.load(open(os.path.join(paths.cache("showdown/2026-12-03"), "payouts.json"))); NF_ = int(sys.argv[3]); PAY = np.zeros(int(NF_ * 1.2) + 10); ps = NF_ / 65666
for a_, b_, v_ in T3: PAY[int(round((a_ - 1) * ps)):int(round(b_ * ps))] = v_
CUM = np.concatenate([[0], np.cumsum(PAY)])
CAP = 50000
MAP = sys.argv[1] if len(sys.argv) > 1 else "proj"
HALF = int(sys.argv[2]); NF = int(sys.argv[3])
def filters(L, sal, team):
    ct = team[L[:, 0]]; nct = (team[L] == ct[:, None]).sum(1); big = np.maximum(nct, 6 - nct); left = CAP - sal
    return {"none": None, "left<1K": left < 1000, "left<2K": left < 2000}
def stats(X, L):
    S = X.shape[0]; best = np.full(S, -1e9, np.float32); p99 = np.zeros(len(L), np.float32); near = np.zeros(len(L), np.int32)
    for a in range(0, len(L), 8000):
        T = replay.lscores(X, L[a:a + 8000]); best = np.maximum(best, T.max(1)); p99[a:a + 8000] = np.partition(T, int(S * .99), axis=0)[int(S * .99)]
    for a in range(0, len(L), 8000): near[a:a + 8000] = (replay.lscores(X, L[a:a + 8000]) >= .97 * best[:, None]).sum(0)
    return p99, near
def run(z, X, team, arank):
    from near28 import orders
    out = {}
    o = orders(z, X)["near97"]; top = z["sal"].max(); A = z["A"]
    lg = (z["mean"] - z["mean"].max()) / 4.0 - (CAP - z["sal"]) / 1000 * 1.0; pf = np.exp(lg - lg.max()); pf /= pf.sum()
    N = NF; cnt = np.bincount(np.random.default_rng(47).choice(len(pf), size=N, p=pf), minlength=len(pf)); mc = pf * N
    fA = np.sort(np.repeat(A, cnt))[::-1]
    above = np.searchsorted(-fA, -A - 0.005, side="right"); tie = np.searchsorted(-fA, -A + 0.005, side="right") - above
    prize = (CUM[np.minimum(above + tie + 1, len(CUM) - 1)] - CUM[np.minimum(above, len(CUM) - 1)]) / (tie + 1)
    L = z["L"]
    for cap in (None, 5):
        m = None if cap is None else (mc <= cap)
        p = pick(o, z, None, 150, min_uniq=1, mask=m); j = p[np.argmin(arank[p])]; out[f"near97 cap{cap}"] = (float(prize[p].sum()), int(arank[p].min()), int(cnt[j]))
        seen, q = set(), []
        for jj in o:
            if len(q) >= 150: break
            if m is not None and not m[jj]: continue
            s6 = frozenset(int(x) for x in L[jj])
            if s6 in seen: continue
            seen.add(s6); q.append(int(jj))
        j = q[int(np.argmin(arank[q]))]; out[f"q24 cap{cap}"] = (float(prize[q].sum()), int(arank[q].min()), int(cnt[j]))
    return out
res = {}
for W in (3, 4, 5, 6, 7, 8, 9, 10, 11, 12):
    b = pickle.load(open(os.path.join(paths.cache("weekly"), f"pool_{W}_7.pkl"), "rb")); P, M = b["players"], b["matrix"]
    games = collections.defaultdict(list)
    for i in M:
        p = P[i]
        if p.get("act") is None or (p.get("status") or "").upper() in ("O", "OUT", "IR") or p["proj"] < 1.0: continue
        games[p["game"]].append(i)
    for g, ids in sorted(games.items()):
        ids = sorted(ids, key=lambda i: -P[i]["proj"])[:20]; pls = [P[i] for i in ids]
        if len({p["team"] for p in pls}) < 2: continue
        order = sorted(range(len(pls)), key=(lambda k: (-pls[k]["proj"], -float(pls[k]["salary"]))) if MAP == "proj" else (lambda k: (-float(pls[k]["salary"]), -pls[k]["proj"]))); so = {k: LADDER[min(r, 19)] for r, k in enumerate(order)}
        pl = [dict(name=p["name"], pos=p["pos"], team=p["team"], sal=so[k], csal=int(1.5 * so[k]), proj=float(p["proj"])) for k, p in enumerate(pls)]
        L, sal = replay.enumerate_lineups(pl, 0); keep = sal >= min(42000, sal.max() - 8000); L, sal = L[keep], sal[keep]
        mu = np.array([p["proj"] for p in pl], np.float32); act = np.array([p["act"] for p in pls], np.float32)
        A = 1.5 * act[L[:, 0]] + act[L[:, 1:]].sum(1); z = dict(L=L, sal=sal, mean=1.5 * mu[L[:, 0]] + mu[L[:, 1:]].sum(1), A=A)
        arank = np.empty(len(L), int); arank[np.argsort(-A, kind="stable")] = np.arange(1, len(L) + 1); arank[A >= A.max() - .005] = 1
        X = np.stack([np.asarray(M[i], np.float32) for i in ids], 1)[HALF * 1000:(HALF + 1) * 1000]
        res[g] = run(z, X, np.array([p["team"] for p in pl]), arank); print(g, flush=True)
json.dump(res, open(os.path.join(paths.cache("showdown"), f"r69_{MAP}_{HALF}_{NF}.json"), "w"))
keys = list(next(iter(res.values())))
for k in keys:
    for lab, cond in (("tune", lambda g: g.split("_")[1] in ("03", "04", "05", "06")), ("hold", lambda g: g.split("_")[1] not in ("03", "04", "05", "06"))):
        v = [res[g][k] for g in res if cond(g)]; ev = np.array([x[0] for x in v]); rk = np.array([x[1] for x in v])
        dd = np.array([x[2] for x in v]); print(f"N {NF} {k:14} {lab}: games {len(v)} mean prize ${ev.mean():,.0f} (fee $3,000) median ${np.median(ev):,.0f} | best lineup {int((rk == 1).sum())} (solo {int(((rk == 1) & (dd == 0)).sum())}) top10 {int((rk <= 10).sum())}")
