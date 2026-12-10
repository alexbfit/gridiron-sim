"""Round 61 (from R60 audit): in low-total games the optimum captain is a TE 20-29% of the time and a QB ~11%, while near97 uses TE 9-11% and QB 20-30%. Rule (fixed a priori): 150 = 30 TE-captain + 15 QB-captain + 105 other-captain lineups, each by near97 u1. lowq = only in games whose projected total is in the lowest third (threshold from TUNE games only); allq = every game.
Was Round 60 (idea queue Q05/Q06/Q07): Showdown captain audits + a priori rules on the 107 synthetic games (argv: map half).
Favored team = higher summed projection; total band from the two teams' summed projections (proxy for the game total).
Audit: share of near97 u1 150 vs the actual optimum and actual top-10 lineups with (a) favored-team captain,
(b) captain position, (c) pass-game captain (QB/WR/TE) without an opposing QB/WR/TE.
Rules (masks, fixed a priori): fav = >= 70% favored captains (quota), pbb = pass-game captain needs opposing pass-game player."""
import os, sys, json, pickle, collections
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import replay
from select_lab import pick
from synth import LADDER
from near28 import orders
MAP = sys.argv[1]; HALF = int(sys.argv[2]); res = {}; THR = float(sys.argv[3]); aud = collections.defaultdict(list)
PASS = ("QB", "WR", "TE")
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
        team = np.array([p["team"] for p in pl]); pos = np.array([p["pos"] for p in pl])
        tp = collections.Counter(); [tp.update({p["team"]: p["proj"]}) for p in pl]; fav = max(tp, key=tp.get); tot = sum(tp.values())
        band = "low" if tot < np.percentile([0], 0) else None
        z = dict(L=L, sal=sal, mean=1.5 * mu[L[:, 0]] + mu[L[:, 1:]].sum(1)); A = 1.5 * act[L[:, 0]] + act[L[:, 1:]].sum(1)
        arank = np.empty(len(L), int); arank[np.argsort(-A, kind="stable")] = np.arange(1, len(L) + 1); arank[A >= A.max() - .005] = 1
        X = np.stack([np.asarray(M[i], np.float32) for i in ids], 1)[HALF * 1000:(HALF + 1) * 1000]
        o = orders(z, X)["near97"]
        cfav = team[L[:, 0]] == fav; ct = team[L[:, 0]]
        passc = np.isin(pos[L[:, 0]], PASS); opp_pass = ((team[L[:, 1:]] != ct[:, None]) & np.isin(pos[L[:, 1:]], PASS)).any(1)
        nob = passc & ~opp_pass
        base = pick(o, z, None, 150, min_uniq=1)
        cp = pos[L[:, 0]]; q = pick(o, z, None, 30, min_uniq=1, mask=cp == "TE") + pick(o, z, None, 15, min_uniq=1, mask=cp == "QB")
        q = q + pick(o, z, None, 150 - len(q), min_uniq=1, mask=~np.isin(cp, ["TE", "QB"]))
        p_f = q if tot <= THR else base; p_b = q
        top10 = np.argsort(-A)[:10]; opt = int(np.argmax(A))
        rec = dict(tot=float(tot), base=int(arank[base].min()), fav=int(arank[p_f].min()), pbb=int(arank[p_b].min()))
        rec.update(fav_base=float(cfav[base].mean()), fav_opt=bool(cfav[opt]), fav_top10=float(cfav[top10].mean()),
                   nob_base=float(nob[base].mean()), nob_opt=bool(nob[opt]), nob_top10=float(nob[top10].mean()),
                   cpos_base=collections.Counter(pos[L[base, 0]].tolist()), cpos_opt=pos[L[opt, 0]])
        res[g] = rec; print(g, {k: v for k, v in rec.items() if k in ("base", "fav", "pbb")}, flush=True)
pickle.dump(res, open(os.path.join(paths.cache("showdown"), f"r60_{MAP}_{HALF}.pkl"), "wb"))
gs = sorted(res); hold = [g for g in gs if g.split("_")[1] not in ("03", "04", "05", "06")]; tune = [g for g in gs if g not in hold]
print("AUDIT all games", len(gs))
print(f"favored captain: near97 150 {np.mean([res[g]['fav_base'] for g in gs]):.2f} | optimum {np.mean([res[g]['fav_opt'] for g in gs]):.2f} | actual top-10 {np.mean([res[g]['fav_top10'] for g in gs]):.2f}")
print(f"pass captain w/o opposing pass player: near97 {np.mean([res[g]['nob_base'] for g in gs]):.2f} | optimum {np.mean([res[g]['nob_opt'] for g in gs]):.2f} | top-10 {np.mean([res[g]['nob_top10'] for g in gs]):.2f}")
tots = np.array([res[g]["tot"] for g in gs]); q = np.percentile(tots, [33, 67])
for lab, lo, hi in (("low", -1, q[0]), ("mid", q[0], q[1]), ("high", q[1], 1e9)):
    gg = [g for g in gs if lo < res[g]["tot"] <= hi]; cb = collections.Counter(); [cb.update(res[g]["cpos_base"]) for g in gg]; n = sum(cb.values())
    co = collections.Counter(res[g]["cpos_opt"] for g in gg)
    print(f"total band {lab} ({len(gg)} games): optimum captain {dict(co)} | near97 captain share {{{', '.join(f'{k}: {v / n:.2f}' for k, v in cb.most_common())}}}")
print("THR", THR, "low games", sum(res[g]["tot"] <= THR for g in gs))
for k in ("base", "fav", "pbb"):
    for lab, gg in (("tune", tune), ("hold", hold)):
        r = np.array([res[g][k] for g in gg]); print(f"{dict(base='base', fav='lowq', pbb='allq')[k]:4} {lab}: games {len(gg)} optimum {int((r == 1).sum())} top10 {int((r <= 10).sum())} median best rank {int(np.median(r))}")
