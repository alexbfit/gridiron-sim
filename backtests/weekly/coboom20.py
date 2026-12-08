"""Round 20: the builder's own final selection (sort by key, then 35% exposure cap; candidates are already min-uniq 4 from
the build) with --rerank coboom vs off, on the cached live candidate pools (400 per week = the Sunday n 50 x 8).
Uses jobs/build_lineups.coboom_order itself. n = 150 and 50."""
import os, sys, json, pickle
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
sys.path.insert(0, os.path.join(paths.REPO, "jobs"))
import numpy as np
import build_lineups as bl
C = paths.cache("weekly"); bars = {int(k): v for k, v in json.load(open(f"{C}/bars.json")).items()}; ex = json.load(open(f"{C}/bars_extra.json"))
fields = {W: [("PA", bars[W])] + [(k, v) for k, v in ex.items() if v["week"] == W] for W in bars}
rows = {}
for W in (3, 4, 5, 6, 8, 10, 11, 12, 13):
    b = pickle.load(open(f"{C}/pool_{W}_7.pkl", "rb")); P, M = b["players"], b["matrix"]
    byid = {i: dict(P[i], site_player_id=i, game_info=P[i]["game"]) for i in P}
    matrix = {i: np.asarray(M[i], np.float32) for i in M}
    stats = lambda ids: bl.lineup_stats(ids, byid, lambda p: p["proj"], {}, matrix)
    L0 = [stats(list(c)) for c in b["cands"]]
    for L in L0: L["act"] = sum(P[i]["act"] or 0 for i in L["ids"])
    for mode in ("none", "coboom"):
        Ls = sorted(L0, key=lambda L: -L["k3"])
        if mode == "coboom": Ls = bl.coboom_order(Ls, byid, matrix, "k3", 0.85, 2.0)
        for n in (150, 50):
            cap = max(1, int(np.ceil(0.35 * n))); used, kept = {}, []
            for L in Ls:
                if len(kept) >= n: break
                if all(used.get(i, 0) < cap for i in L["ids"]):
                    kept.append(L)
                    for i in L["ids"]: used[i] = used.get(i, 0) + 1
            a = np.array([L["act"] for L in kept])
            rows[(W, mode, n)] = [(fn, a.max() - f["first"], int((a >= f["top01"]).sum()), int((a >= f["first"] - .005).sum()), len(kept)) for fn, f in fields[W]]
    print(W, {k[1:]: round(v[0][1], 1) for k, v in rows.items() if k[0] == W}, flush=True)
for n in (150, 50):
    for mode in ("none", "coboom"):
        for lab, ws in (("tune", (3, 4, 5, 6)), ("hold", (8, 10, 11, 12, 13))):
            g = [rows[(W, mode, n)][0][1] for W in ws]; al = [x for W in ws for x in rows[(W, mode, n)]]
            print(f"n {n} {mode:6} {lab}: weekly PA gaps {' '.join(f'{x:+6.1f}' for x in g)} mean {np.mean(g):+6.1f} | fields 1st {sum(x[3] > 0 for x in al)}/{len(al)} top-0.1% {sum(x[2] for x in al)} | kept {min(x[4] for x in al)}")
