"""Round 37 (from r36): n 150/50, rank blends rank(k3)+w*rank(t01_fit). Round 36: re-sort the live 400 by rate of beating the pre-lock modelled field's top-0.1% / top-1% line
(fieldfit_<W>.npz 'fit' = sampler re-weighted to look like real fields, trained on other weeks; 'proj' = raw sampler),
then the builder's real final step (35% exposure cap), n 150. Seeds 7/11/13, seed-7 matrix, as noise26."""
import os, sys, json, pickle
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
sys.path.insert(0, os.path.join(paths.REPO, "jobs"))
import numpy as np
import build_lineups as bl
C = paths.cache("weekly"); bars = {int(k): v for k, v in json.load(open(f"{C}/bars.json")).items()}; ex = json.load(open(f"{C}/bars_extra.json"))
fields = {W: [bars[W]] + [v for v in ex.values() if v["week"] == W] for W in bars}
KEYS = ("k3", "t01_fit", "bl0.5", "bl1", "bl2")
out = {}
for W in (3, 4, 5, 6, 8, 10, 11, 12):
    b7 = pickle.load(open(f"{C}/pool_{W}_7.pkl", "rb")); P, M = b7["players"], b7["matrix"]; fz = np.load(f"{C}/fieldfit_{W}.npz")
    byid = {i: dict(P[i], site_player_id=i, game_info=P[i]["game"]) for i in P}; matrix = {i: np.asarray(M[i], np.float32) for i in M}
    zero = np.zeros(len(fz["fit_bar01"]), np.float32)
    for s in (7, 11, 13):
        b = b7 if s == 7 else pickle.load(open(f"{C}/pool_{W}_{s}.pkl", "rb"))
        Ls = []
        for c in b["cands"]:
            c = [i for i in c if i in byid]
            if len(c) != 9: continue
            L = bl.lineup_stats(c, byid, lambda p: p["proj"], {}, matrix); L["act"] = sum(P[i]["act"] or 0 for i in c)
            T = sum(matrix.get(i, zero) for i in c)
            L["t01_fit"] = (T >= fz["fit_bar01"]).mean(); L["t1_fit"] = (T >= fz["fit_bar1"]).mean()
            L["exc01_fit"] = np.maximum(T - fz["fit_bar01"], 0).mean(); L["t01_proj"] = (T >= fz["proj_bar01"]).mean()
            Ls.append(L)
        from scipy.stats import rankdata
        rk = rankdata([-L["k3"] for L in Ls]); rt = rankdata([-L["t01_fit"] for L in Ls])
        for w in (0.5, 1, 2):
            for L, a_, b_ in zip(Ls, rk, rt): L[f"bl{w:g}"] = -(a_ + w * b_)
        for key, n in [(k, n) for k in KEYS for n in (150, 50)]:
            Ls.sort(key=lambda L: (-L[key], -L["k3"]))
            cap, used, kept = int(np.ceil(.35 * n)), {}, []
            for L in Ls:
                if len(kept) >= n: break
                if all(used.get(i, 0) < cap for i in L["ids"]):
                    kept.append(L)
                    for i in L["ids"]: used[i] = used.get(i, 0) + 1
            a = np.array([L["act"] for L in kept]); out[(W, s, key, n)] = (a.max() - bars[W]["first"], sum(int((a >= f["top01"]).sum()) for f in fields[W]))
    print(W, "done", flush=True)
for key, n in [(k, n) for n in (150, 50) for k in KEYS]:
    for lab, ws in (("tune", (3, 4, 5, 6)), ("hold", (8, 10, 11, 12))):
        m = [np.mean([out[(W, s, key, n)][0] for W in ws]) for s in (7, 11, 13)]; t = [sum(out[(W, s, key, n)][1] for W in ws) for s in (7, 11, 13)]
        best = [max(out[(W, s, key, n)][0] for s in (7, 11, 13)) for W in ws]
        print(f"n{n} {key:8} {lab}: gap by seed {' '.join(f'{x:+.1f}' for x in m)} -> {np.mean(m):+.1f} +/- {np.std(m):.1f} | top-0.1% {t} | best gap per week {[round(x, 1) for x in best]}")
