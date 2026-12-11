"""Round 46 (from noise26): final sort by mean+k*sd (k 2/3/4/5), p99, p99.9. Round 26a: live builder baseline across its own seeds (7, 11, 13). Seed-7 sim matrix for k3, real actuals; builder
selection k3 + 35% cap; n 150 and 50."""
import os, sys, json, pickle
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
sys.path.insert(0, os.path.join(paths.REPO, "jobs"))
import numpy as np
import build_lineups as bl
KEYS = ('k2', 'k3', 'k4', 'k5', 'p99', 'p999')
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
            L = bl.lineup_stats(c, byid, lambda p: p["proj"], {}, matrix); L["act"] = sum(P[i]["act"] or 0 for i in c); T = sum(matrix[i] if i in matrix else np.full(2000, P[i]["proj"], np.float32) for i in c)
            mu, sd = float(T.mean()), float(T.std()); L.update({f"k{k}": mu + k * sd for k in (2, 3, 4, 5)}); L["p99"], L["p999"] = np.percentile(T, [99, 99.9]); Ls.append(L)
        for key, n in [(key, n) for key in KEYS for n in (150, 50)]:
            Ls.sort(key=lambda L: -L[key])
            cap, used, kept = int(np.ceil(.35 * n)), {}, []
            for L in Ls:
                if len(kept) >= n: break
                if all(used.get(i, 0) < cap for i in L["ids"]):
                    kept.append(L)
                    for i in L["ids"]: used[i] = used.get(i, 0) + 1
            a = np.array([L["act"] for L in kept]); out[(W, s, key, n)] = (a.max() - bars[W]["first"], sum(int((a >= f["top01"]).sum()) for f in fields[W]), len(kept))
for key, n in [(key, n) for n in (150, 50) for key in KEYS]:
    for lab, ws in (("tune", (3, 4, 5, 6)), ("hold 8-12", (8, 10, 11, 12))):
        m = [np.mean([out[(W, s, key, n)][0] for W in ws]) for s in (7, 11, 13)]; t = [sum(out[(W, s, key, n)][1] for W in ws) for s in (7, 11, 13)]
        print(f"n {n:3} {key:4} {lab}: mean gap by seed 7/11/13 {' '.join(f'{x:+.1f}' for x in m)} -> {np.mean(m):+.1f} +/- {np.std(m):.1f} | top-0.1% {t} | kept min {min(out[(W, s, key, n)][2] for W in ws for s in (7, 11, 13))}")
