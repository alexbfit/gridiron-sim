"""Round 38 (from noise26): exposure cap 20/25/35/50/100%, 3 seeds. Round 26a: live builder baseline across its own seeds (7, 11, 13). Seed-7 sim matrix for k3, real actuals; builder
selection k3 + 35% cap; n 150 and 50."""
import os, sys, json, pickle
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
sys.path.insert(0, os.path.join(paths.REPO, "jobs"))
import numpy as np
import build_lineups as bl
C = paths.cache("weekly"); bars = {int(k): v for k, v in json.load(open(f"{C}/bars.json")).items()}; ex = json.load(open(f"{C}/bars_extra.json"))
fields = {W: [bars[W]] + [v for v in ex.values() if v["week"] == W] for W in bars}
out = {}
for W in (3, 4, 5, 6, 8, 10, 11, 12):
    b7 = pickle.load(open(f"{C}/pool_{W}_7.pkl", "rb")); P, M = b7["players"], b7["matrix"]
    byid = {i: dict(P[i], site_player_id=i, game_info=P[i]["game"]) for i in P}; matrix = {i: np.asarray(M[i], np.float32) for i in M}
    for s in (7, 11, 13):
        b = b7 if s == 7 else pickle.load(open(f"{C}/pool_{W}_{s}.pkl", "rb"))
        Ls = []
        for c in b["cands"]:
            c = [i for i in c if i in byid]
            if len(c) != 9: continue
            L = bl.lineup_stats(c, byid, lambda p: p["proj"], {}, matrix); L["act"] = sum(P[i]["act"] or 0 for i in c); Ls.append(L)
        Ls.sort(key=lambda L: -L["k3"])
        for n, cp in [(n, cp) for n in (150, 50) for cp in (.2, .25, .35, .5, 1.0)]:
            cap, used, kept = int(np.ceil(cp * n)), {}, []
            for L in Ls:
                if len(kept) >= n: break
                if all(used.get(i, 0) < cap for i in L["ids"]):
                    kept.append(L)
                    for i in L["ids"]: used[i] = used.get(i, 0) + 1
            a = np.array([L["act"] for L in kept]); out[(W, s, n, cp)] = (a.max() - bars[W]["first"], sum(int((a >= f["top01"]).sum()) for f in fields[W]), len(kept))
for n, cp in [(n, cp) for n in (150, 50) for cp in (.2, .25, .35, .5, 1.0)]:
    for lab, ws in (("tune", (3, 4, 5, 6)), ("hold 8-12", (8, 10, 11, 12))):
        m = [np.mean([out[(W, s, n, cp)][0] for W in ws]) for s in (7, 11, 13)]; t = [sum(out[(W, s, n, cp)][1] for W in ws) for s in (7, 11, 13)]
        print(f"n {n:3} cap {cp:.2f} {lab}: mean gap by seed 7/11/13 {' '.join(f'{x:+.1f}' for x in m)} -> {np.mean(m):+.1f} +/- {np.std(m):.1f} | top-0.1% {t} | kept min {min(out[(W, s, n, cp)][2] for W in ws for s in (7, 11, 13))}")
