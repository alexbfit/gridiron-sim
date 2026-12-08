"""Round 24b: can we pick the game? Pre-lock rank (sim mean fantasy points of the game, and sim P(top game)) of the real
top game and the winner's biggest game; and how our 150 spread their biggest game across games."""
import os, sys, json, pickle, collections
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
import numpy as np
import lib
C = paths.cache("weekly"); bars = {int(k): v for k, v in json.load(open(f"{C}/bars.json")).items()}
ranks = []
for W in sorted(bars):
    b = pickle.load(open(f"{C}/pool_{W}_7.pkl", "rb")); P, M = b["players"], b["matrix"]; bn = lib.byname(P)
    games = sorted({p["game"] for p in P.values()})
    G = np.stack([sum(np.asarray(M[i], np.float32) for i in M if P[i]["game"] == g and P[i]["pos"] != "DST") if any(P[i]["game"] == g for i in M) else np.zeros(2000) for g in games], 1)
    ptop = np.bincount(G.argmax(1), minlength=len(games)) / len(G); mean = G.mean(0)
    real = np.array([sum((P[i].get("act") or 0) for i in P if P[i]["game"] == g and P[i]["pos"] != "DST") for g in games])
    rm = {g: r for r, g in enumerate(np.array(games)[np.argsort(-mean)])}; rp = {g: r for r, g in enumerate(np.array(games)[np.argsort(-ptop)])}
    top = games[int(real.argmax())]
    ps = [P[bn[x.strip()]] for x in bars[W]["top"][0]["lineup"] if x.strip() in bn]; wg = collections.Counter(p["game"] for p in ps).most_common(1)[0][0]
    ours = collections.Counter(collections.Counter(P[i]["game"] for i in c).most_common(1)[0][0] for c in b["cands"])
    share = lambda g: ours.get(g, 0) / len(b["cands"])
    print(f"wk {W:2} ({len(games)} games): real top game sim-mean rank {rm[top] + 1}, P(top) rank {rp[top] + 1} (P {ptop[games.index(top)]:.2f}); "
          f"winner's game rank {rm[wg] + 1}; our pool's share stacking the real top game {share(top):.0%}, winner's game {share(wg):.0%}; our top stacked game rank {rm[ours.most_common(1)[0][0]] + 1} ({ours.most_common(1)[0][1] / len(b['cands']):.0%})")
    ranks.append((rm[top], rp[top], ptop[games.index(top)], share(top), len(games)))
r = np.array(ranks)
print(f"\nReal top game: median sim-mean rank {np.median(r[:, 0]) + 1:.0f} of ~{np.median(r[:, 4]):.0f}, in sim top 3: {np.mean(r[:, 0] < 3):.0%}; mean sim P(top) {r[:, 2].mean():.2f} vs uniform {np.mean(1 / r[:, 4]):.2f}; our pool's share stacking it {r[:, 3].mean():.0%}")
