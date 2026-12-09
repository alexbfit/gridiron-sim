"""RM11 (Q20): Showdown captain ownership band. Pre-lock captain ownership = the lab's field model (model_copies summed by
captain). Audit near97 / near97 cap5 picks' captain-ownership mix vs the real top-100's, then a rule: lineups whose captain is
projected >= 20% captain-owned limited to 40% (60 of 150), back-filled in near97 order. Real labs, full + 4 blocks."""
import os, sys, collections
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/showdown"); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import replay, rules as R
from near28 import near_multi
from rm7 import pick
def pick_cap(order, L, hi, lim, mask=None, n=150):
    out, nh, sets = [], 0, []
    for j in order:
        if len(out) >= n: break
        if mask is not None and not mask[j]: continue
        if hi[j] and nh >= lim: continue
        s = set(int(x) for x in L[j, 1:]) | {(-1, int(L[j, 0]))}
        if any(len(s - t) < 1 for t in sets): continue
        out.append(int(j)); sets.append(s); nh += int(hi[j])
    return out
for tag in ("2026-12-03", "2026-12-07"):
    z = R.load(tag); pl, X = replay.load_inputs(tag); X = X[:10000]; L = z["L"]; mc = z["model_copies"]; rc = z["real_copies"]
    pc = np.bincount(L[:, 0], weights=mc, minlength=len(pl)) / mc.sum(); rcpt = np.bincount(L[:, 0], weights=rc, minlength=len(pl)) / rc.sum()
    top = np.nonzero((z["rank"] <= 100) & (rc > 0))[0]
    print(tag, "model vs real captain own (top 6):", [(z["names"][c][:12], round(pc[c] * 100), round(rcpt[c] * 100)) for c in np.argsort(-rcpt)[:6]])
    print(tag, "real top-100 lineups (played): share with real cpt own >= 20%:", round(float((rcpt[L[top, 0]] >= .2).mean()), 2), "n", len(top))
    res = collections.defaultdict(list)
    for lab, sl in [("full", slice(0, 10000))] + [(f"b{k+1}", slice(k * 2500, (k + 1) * 2500)) for k in range(4)]:
        nr, _ = near_multi(X[sl], L, fracs=(.97,)); o = np.lexsort((-z["mean"], -nr[.97])); hi = pc[L[:, 0]] >= .2
        for on, m, lim in (("near97", None, 150), ("near97 hi<=40%", None, 60), ("near97 hi<=20%", None, 30), ("cap5", mc <= 5, 150), ("cap5 hi<=40%", mc <= 5, 60), ("cap5 hi<=20%", mc <= 5, 30)):
            p = np.array(pick_cap(o, L, hi, lim, m)); res[on].append((int(z["rank"][p].min()), float(hi[p].mean())))
    for on, v in res.items():
        v = np.array(v); print(f"{tag} {on:15} best {v[:, 0].astype(int).tolist()} median {int(np.median(v[:, 0]))} | share of picks with 20%+ captain {v[:, 1].mean():.2f}")
