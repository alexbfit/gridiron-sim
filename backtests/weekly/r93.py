"""Round 93 (Q78 follow-up): Alex enters the first 20 of the 50 built. The live 35% cap is applied over 50, so the first 20
(k3 order) can hold one core 18 of 20 times (R92: max exposure 16-18/20 in every played week). Replay test on each week's
stored matrix, live candidates seeds 7/11/13: the first 20 of a 50 built with a 35% cap over 50 vs 20 picked with a 35% cap
over 20, vs no cap. Mean actual of the 20, best of the 20, max exposure."""
import os, sys, pickle, collections
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
import numpy as np
C = paths.cache("weekly"); rows = []
def sel(order, cands, n, cap):
    cnt = collections.Counter(); out = []
    for j in order:
        if cap and any(cnt[i] >= cap * n for i in cands[j]): continue
        out.append(j); cnt.update(cands[j])
        if len(out) == n: break
    return out
for W in (3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13):
    for s in (7, 11, 13):
        f = f"{C}/pool_{W}_{s}.pkl"
        if not os.path.exists(f): continue
        b7 = pickle.load(open(f"{C}/pool_{W}_7.pkl", "rb")); Pl = {str(k): v for k, v in b7["players"].items()}; M = {str(k): np.asarray(v, np.float32) for k, v in b7["matrix"].items()}
        cands = [tuple(str(i) for i in c) for c in pickle.load(open(f, "rb"))["cands"]]; cands = [c for c in cands if all(i in M for i in c)]
        k = np.array([(lambda t: t.mean() + 3 * t.std())(sum(M[i] for i in c)) for c in cands]); a = np.array([sum(Pl[i]["act"] or 0 for i in c) for c in cands]); o = np.argsort(-k)
        r = {}
        for lab, picks in (("cap50 first20", sel(o, cands, 50, .35)[:20]), ("cap20", sel(o, cands, 20, .35)), ("nocap", list(o[:20]))):
            mx = collections.Counter(i for j in picks for i in cands[j]).most_common(1)[0][1]; r[lab] = (a[picks].mean(), a[picks].max(), mx)
        rows.append((W, s, r)); print(W, s, {k_: tuple(round(x, 1) for x in v) for k_, v in r.items()}, flush=True)
for lab in rows[0][2]:
    for grp, ws in (("tune 3-6", (3, 4, 5, 6)), ("hold 7-13", (7, 8, 9, 10, 11, 12, 13))):
        v = [r[lab] for W, s, r in rows if W in ws]
        print(f"{lab:14} {grp}: mean act {np.mean([x[0] for x in v]):.1f} | best {np.mean([x[1] for x in v]):.1f} | max exposure {np.mean([x[2] for x in v]):.1f}/20 (n {len(v)})")
