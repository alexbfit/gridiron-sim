"""Round 16: do the sim's joint draws predict which same-game pairs boom together? Boom = above the player's own sim p90.
Sim lift = P(both boom) / (P(a) P(b)). Grade: AUC of lift for real co-boom pairs, and real co-boom rate by lift bin."""
import os, sys, pickle, collections, itertools
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
import numpy as np
from scipy.stats import mannwhitneyu
C = paths.cache("weekly"); rows = []
for W in (3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13):
    b = pickle.load(open(f"{C}/pool_{W}_7.pkl", "rb")); P, M = b["players"], b["matrix"]
    ids = [i for i in M if P[i].get("act") is not None and P[i]["proj"] >= 3 and (P[i].get("status") or "").upper() not in ("O", "OUT", "IR")]
    X = np.stack([np.asarray(M[i], np.float32) for i in ids], 1); p90 = np.quantile(X, .9, axis=0); B = (X > p90).astype(np.float32)
    act = np.array([P[i]["act"] for i in ids]); rb = act > p90; pb = B.mean(0); J = (B.T @ B) / len(B)
    byg = collections.defaultdict(list)
    for k, i in enumerate(ids): byg[P[i]["game"]].append(k)
    for g, ks in byg.items():
        for a, c in itertools.combinations(ks, 2):
            same = P[ids[a]]["team"] == P[ids[c]]["team"]
            rows.append((W, J[a, c] / (pb[a] * pb[c]), bool(rb[a] and rb[c]), same, bool(rb[a]), bool(rb[c]), P[ids[a]]["pos"] + "-" + P[ids[c]]["pos"]))
import numpy as np
R = np.array([(w, l, y, s) for w, l, y, s, *_ in rows], dtype=object)
for lab, ws in (("tune 3-6", (3, 4, 5, 6)), ("hold 7-13", (7, 8, 9, 10, 11, 12, 13))):
    sub = [r for r in rows if r[0] in ws]; l = np.array([r[1] for r in sub]); y = np.array([r[2] for r in sub])
    u = mannwhitneyu(l[y], l[~y]); auc = u.statistic / (y.sum() * (~y).sum())
    # independent single-boom rates, to see if real co-booms exceed independence
    pa = np.array([r[4] for r in sub]); pc = np.array([r[5] for r in sub])
    print(f"{lab}: {len(sub)} pairs, real co-booms {y.sum()} ({y.mean():.3%}); expected if independent given real single booms "
          f"{(pa.mean() * pc.mean()):.3%}; AUC of sim lift {auc:.3f} (p {u.pvalue:.3g})")
    qs = np.quantile(l, [0, .5, .8, .95, 1])
    for lo, hi in zip(qs[:-1], qs[1:]):
        m = (l >= lo) & (l <= hi); print(f"   sim lift {lo:5.2f}-{hi:5.2f}: n {m.sum():5}, real co-boom rate {y[m].mean():.3%}, real lift {y[m].mean() / max(pa[m].mean() * pc[m].mean(), 1e-9):.2f}")
    for s in (True, False):
        m = np.array([r[3] for r in sub]) == s
        print(f"   {'same team' if s else 'opponents'}: sim lift mean {l[m].mean():.2f}, real co-boom {y[m].mean():.3%} vs independent {pa[m].mean() * pc[m].mean():.3%} -> real lift {y[m].mean() / (pa[m].mean() * pc[m].mean()):.2f}")
