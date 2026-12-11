"""Round 11: the stream's ownership shape ("~6 chalk, nobody under 5%, 1-2 under 15%").
A) Descriptive with REAL ownership: share of all entries vs top-0.1% entries that fit it, classic weeks 3-13.
B) As a pre-lock filter with OUR modeled ownership on the live 400 pools (k3, 150), tune 3-6 / hold 8-13."""
import os, sys, json, pickle
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
import numpy as np
import lib
C = paths.cache("weekly"); bars = {int(k): v for k, v in json.load(open(f"{C}/bars.json")).items()}
def shape(owns, chalk=20):
    o = np.array(owns); return dict(nchalk=int((o >= chalk).sum()), min=float(o.min()), u5=int((o < 5).sum()), u15=int((o < 15).sum()))
def fits(s): return s["u5"] == 0 and 1 <= s["u15"] <= 2
print("A) real ownership")
for W in sorted(bars):
    b = pickle.load(open(f"{C}/pool_{W}_7.pkl", "rb")); P = b["players"]
    own, _ = lib.real_table(W, P)
    F = lib.field_lineups(W, P, n=20000, top=int(bars[W]["entries"] * .001))
    ntop = int(bars[W]["entries"] * .001)
    sh = [shape([own.get(i, 0) for i in ids]) for ids, _, _ in F]
    top = [s for (ids, pts, rk), s in zip(F, sh) if rk <= ntop]; rest = sh[len(top):]
    print(f"  wk {W:>2}: fits shape  all {np.mean([fits(s) for s in rest]):.1%}  top-0.1% {np.mean([fits(s) for s in top]):.1%} | "
          f"any player <5%: all {np.mean([s['u5'] > 0 for s in rest]):.0%} top {np.mean([s['u5'] > 0 for s in top]):.0%} | chalk(>=20%) avg all {np.mean([s['nchalk'] for s in rest]):.1f} top {np.mean([s['nchalk'] for s in top]):.1f}")
print("B) modeled ownership filter on live pools (k3, 150, min-uniq 3)")
res = {}
for W in sorted(bars):
    b = pickle.load(open(f"{C}/pool_{W}_7.pkl", "rb")); P, M = b["players"], b["matrix"]
    dr = lambda i: np.asarray(M[i], np.float32) if i in M else np.full(2000, P[i]["proj"], np.float32)
    pool = b["cands"]; A = np.array([sum(P[i]["act"] or 0 for i in lu) for lu in pool]); T = np.stack([sum(dr(i) for i in lu) for lu in pool], 1)
    k3 = T.mean(0) + 3 * T.std(0); sh = [shape([P[i].get("own") or 0 for i in lu]) for lu in pool]
    for nm, ok in (("all", [True] * len(pool)), ("no player <5% modeled", [s["u5"] == 0 for s in sh]), ("shape (none <5%, 1-2 <15%)", [fits(s) for s in sh]),
                   ("at least one <5%", [s["u5"] > 0 for s in sh])):
        picks, sets = [], []
        for j in np.argsort(-k3):
            if not ok[j]: continue
            s = set(pool[j])
            if any(len(s - t) < 3 for t in sets): continue
            picks.append(j); sets.append(s)
            if len(picks) >= 150: break
        res[(W, nm)] = (float(A[picks].max() - bars[W]["first"]) if picks else np.nan, int((A[picks] >= bars[W]["top01"]).sum()) if picks else 0, len(picks))
for nm in ("all", "no player <5% modeled", "shape (none <5%, 1-2 <15%)", "at least one <5%"):
    for sp, ws in (("tune", (3, 4, 5, 6)), ("hold", (8, 10, 11, 12, 13))):
        v = [res[(w, nm)] for w in ws]
        print(f"  {nm:28} {sp}: gap {np.nanmean([x[0] for x in v]):+.1f}  top0.1% {sum(x[1] for x in v)}  lineups avail {[x[2] for x in v]}")
