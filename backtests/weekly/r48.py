"""Round 48: same-salary pivot (dfsOS). Pivot copy of each live candidate: swap its most-owned non-QB player for a
same-position player within $300 with the lowest sim correlation to the rest (seed-7 matrix), builder rules kept.
Reserve 10%/20% of slots for the best pivots by k3, then k3 + 35% cap. Seeds 7/11/13."""
import os, sys, json, pickle
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
sys.path.insert(0, os.path.join(paths.REPO, "backtests", "harness")); sys.path.insert(0, os.path.join(paths.REPO, "jobs"))
import numpy as np
from lib import rules
import build_lineups as bl
C = paths.cache("weekly"); bars = {int(k): v for k, v in json.load(open(f"{C}/bars.json")).items()}; ex = json.load(open(f"{C}/bars_extra.json"))
fields = {W: [bars[W]] + [v for v in ex.values() if v["week"] == W] for W in bars}
out = {}; VARS = (0, .1, .2)
for W in (3, 4, 5, 6, 8, 10, 11, 12):
    b7 = pickle.load(open(f"{C}/pool_{W}_7.pkl", "rb")); P, M = b7["players"], b7["matrix"]
    byid = {i: dict(P[i], site_player_id=i, game_info=P[i]["game"]) for i in P}; matrix = {i: np.asarray(M[i], np.float32) for i in M}
    bypos = {}
    for i in M:
        if P[i]["proj"] >= 1 and (P[i].get("status") or "").upper() not in ("O", "OUT", "IR"): bypos.setdefault(P[i]["pos"], []).append(i)
    def stats(c):
        L = bl.lineup_stats(c, byid, lambda p: p["proj"], {}, matrix); L["act"] = sum(P[i]["act"] or 0 for i in c); return L
    def pivot(c):
        c = list(c); sal = sum(P[i]["salary"] for i in c)
        for x in sorted([i for i in c if P[i]["pos"] != "QB"], key=lambda i: -(P[i]["own"] or 0))[:1]:
            rest = sum(matrix[i] for i in c if i != x and i in matrix)
            best, bc = None, 9
            for y in bypos.get(P[x]["pos"], []):
                if y in c or abs(P[y]["salary"] - P[x]["salary"]) > 300 or sal - P[x]["salary"] + P[y]["salary"] > 50000: continue
                nc = [y if i == x else i for i in c]
                if not rules(nc, P)["ok"]: continue
                r = np.corrcoef(matrix[y], rest)[0, 1]
                if r < bc: best, bc = nc, r
            return best
    for s in (7, 11, 13):
        b = b7 if s == 7 else pickle.load(open(f"{C}/pool_{W}_{s}.pkl", "rb"))
        cands = [c for c in ([i for i in c if i in byid] for c in b["cands"]) if len(c) == 9]
        live = [stats(c) for c in cands]; seen = {tuple(sorted(c)) for c in cands}; piv = []
        for c in cands:
            pc = pivot(c)
            if pc and tuple(sorted(pc)) not in seen: seen.add(tuple(sorted(pc))); piv.append(stats(pc))
        piv.sort(key=lambda L: -L["k3"])
        for share in VARS:
            for n in (150, 50):
                res_n = int(round(share * n)); Ls = [(L, True) for L in piv[:res_n * 3]] + [(L, False) for L in sorted(live, key=lambda L: -L["k3"])]
                cap, used, kept, nx = int(np.ceil(.35 * n)), {}, [], 0
                for L, isx in Ls:
                    if len(kept) >= n: break
                    if isx and nx >= res_n: continue
                    if all(used.get(i, 0) < cap for i in L["ids"]):
                        kept.append(L); nx += isx
                        for i in L["ids"]: used[i] = used.get(i, 0) + 1
                a = np.array([L["act"] for L in kept]); out[(W, s, share, n)] = (a.max() - bars[W]["first"], sum(int((a >= f["top01"]).sum()) for f in fields[W]))
        if s == 7: print(W, "pivots", len(piv), "best pivot act vs 1st", round(max(L["act"] for L in piv) - bars[W]["first"], 1), flush=True)
for n in (150, 50):
    for share in VARS:
        for lab, ws in (("tune", (3, 4, 5, 6)), ("hold", (8, 10, 11, 12))):
            m = [np.mean([out[(W, s, share, n)][0] for W in ws]) for s in (7, 11, 13)]; t = [sum(out[(W, s, share, n)][1] for W in ws) for s in (7, 11, 13)]
            print(f"n {n:3} pivots {share:.0%} {lab}: gap by seed {' '.join(f'{x:+.1f}' for x in m)} -> {np.mean(m):+.1f} +/- {np.std(m):.1f} | top-0.1% {t}")
