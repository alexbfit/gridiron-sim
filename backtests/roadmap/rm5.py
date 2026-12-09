"""RM5 (Q13): which contest-level metric has the best signal-to-noise? Rules re-scored on the live 400 (seeds 7/11/13):
c35 (baseline), cap20, cap50, cap100, gf0.8 (RM4 QB-game floor), k1 (mean + 1 sd sort), mean (mean sort).
Metrics per week-seed (weeks 3-6, 8, 10-12; n 150 and 50): gap of best to 1st, log10 rank of best in the real field,
share of the n in the field's top 1% / top 10%, mean actual points of the n, prize $ (Play-Action table, real field, ties
split). For each metric: noise = sd of seed-to-seed differences of the SAME rule (c35 s vs s'), MDE = 2*noise/sqrt(8 wks);
signal = paired diff vs c35 (mean over week-seeds) / its sd * sqrt(n) (t)."""
import os, sys, json, pickle
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rm4 import greedy  # noqa
C = paths.cache("weekly"); bars = {int(k): v for k, v in json.load(open(f"{C}/bars.json")).items()}
PAY = json.load(open(f"{C}/payouts.json"))["play_action"]
WEEKS = (3, 4, 5, 6, 8, 10, 11, 12); SEEDS = (7, 11, 13); RULES = ("c35", "cap20", "cap50", "cap100", "gf0.8", "k1", "mean")
MET = ("gap", "logrank", "top1sh", "top10sh", "meanpts", "prize")

def sel(order, cands, N, capf):
    cap, used, kept = np.ceil(capf * N), {}, []
    for j in order:
        if len(kept) >= N: break
        if all(used.get(i, 0) < cap for i in cands[j]):
            kept.append(j)
            for i in cands[j]: used[i] = used.get(i, 0) + 1
    return kept

out = {}
for W in WEEKS:
    b7 = pickle.load(open(f"{C}/pool_{W}_7.pkl", "rb")); P, M = b7["players"], b7["matrix"]; S = len(next(iter(M.values())))
    dr = lambda i: np.asarray(M[i], float) if i in M else np.full(S, P[i]["proj"])
    F = -np.sort(-np.asarray(pickle.load(open(f"{C}/field_{W}.pkl", "rb")), float)); NF = len(F)
    tab = np.zeros(NF + 200)
    for a, b, v in PAY: tab[a - 1:min(b, NF + 200)] = v
    cs = np.concatenate([[0], np.cumsum(tab)])
    games = sorted({P[i]["game"] for i in M}); gid = {g: k for k, g in enumerate(games)}; GT = np.zeros((S, len(games)))
    for i in M: GT[:, gid[P[i]["game"]]] += dr(i)
    pg = np.bincount(GT.argmax(1), minlength=len(games)) / S
    for s in SEEDS:
        b = b7 if s == 7 else pickle.load(open(f"{C}/pool_{W}_{s}.pkl", "rb")); cands = [tuple(c) for c in b["cands"] if len(c) == 9]
        T = np.stack([sum(dr(i) for i in c) for c in cands], 1); mu, sd = T.mean(0), T.std(0); A = np.array([sum(P[i]["act"] or 0 for i in c) for c in cands])
        qg = np.array([gid[P[next(i for i in c if P[i]["pos"] == "QB")]["game"]] for c in cands]); o = np.argsort(-(mu + 3 * sd))
        for N in (150, 50):
            ks = {"c35": sel(o, cands, N, .35), "cap20": sel(o, cands, N, .20), "cap50": sel(o, cands, N, .50), "cap100": sel(o, cands, N, 1.0),
                  "k1": sel(np.argsort(-(mu + sd)), cands, N, .35), "mean": sel(np.argsort(-mu), cands, N, .35)}
            kept, used = [], {}
            for g in np.argsort(-pg):
                q = int(round(pg[g] * N * .8))
                if q: kept, used = greedy([j for j in o if qg[j] == g], cands, N, used, kept, need=min(N, len(kept) + q))
            ks["gf0.8"], _ = greedy(o, cands, N, used, kept)
            for R_, kp in ks.items():
                a = A[kp]; ahead = np.searchsorted(-F, -a, "left"); tie = np.searchsorted(-F, -a, "right") - ahead
                prize = ((cs[ahead + tie + 1] - cs[ahead]) / (tie + 1)).sum()   # approx: our entries don't push each other
                out[(W, s, N, R_)] = dict(gap=a.max() - bars[W]["first"], logrank=-np.log10(ahead.min() + 1), top1sh=(a >= bars[W]["top1"]).mean(),
                                          top10sh=(a >= bars[W]["top10"]).mean(), meanpts=a.mean(), prize=prize / (3 * len(a)))
pickle.dump(out, open(os.path.dirname(os.path.abspath(__file__)) + "/rm5.pkl", "wb"))
for N in (150, 50):
    print(f"=== n {N}")
    for m in MET:
        noise = np.std([out[(W, s, N, "c35")][m] - out[(W, t, N, "c35")][m] for W in WEEKS for s in SEEDS for t in SEEDS if s < t]) / np.sqrt(2)
        row = [f"{m:8} noise {noise:7.3f} MDE {2*noise*np.sqrt(2)/np.sqrt(len(WEEKS)):7.3f} |"]
        for R_ in RULES[1:]:
            d = np.array([out[(W, s, N, R_)][m] - out[(W, s, N, "c35")][m] for W in WEEKS for s in SEEDS])
            dw = d.reshape(len(WEEKS), len(SEEDS)).mean(1); t = dw.mean() / (dw.std(ddof=1) / np.sqrt(len(WEEKS)) + 1e-12)
            row.append(f"{R_} {dw.mean():+.3f} t{t:+.1f} w+{int((dw > 1e-9).sum())}")
        print(" ".join(row))
