"""Round 65: real-field check of R61's captain quota (30 TE-captain + 15 QB-captain + 105 other, near97 u1) and of
Q08 (K / DST share) on 12/3 and 12/7. Full 10k + 4 blocks of 2.5k. Also audits K/DST share of near97 150 vs real top-100."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import replay, rules as R
from select_lab import pick
from near28 import near_multi
for tag in ("2026-12-03", "2026-12-07"):
    z = R.load(tag); pl, X = replay.load_inputs(tag); X = X[:10000]; L = z["L"]; pos = np.array([p["pos"] for p in pl]); cp = pos[L[:, 0]]
    hasK = (pos[L] == "K").any(1); hasD = (pos[L] == "DST").any(1); top100 = np.argsort(z["rank"])[:100]
    out = {}
    for lab, XX in [("full", X)] + [(f"b{k + 1}", X[k * 2500:(k + 1) * 2500]) for k in range(4)]:
        nr, _ = near_multi(XX, L, fracs=(.97,)); o = np.lexsort((-z["mean"], -nr[.97].astype(float)))
        base = pick(o, z, None, 150, min_uniq=1)
        q = pick(o, z, None, 30, min_uniq=1, mask=cp == "TE") + pick(o, z, None, 15, min_uniq=1, mask=cp == "QB"); q = q + pick(o, z, None, 150 - len(q), min_uniq=1, mask=~np.isin(cp, ["TE", "QB"]))
        kd = pick(o, z, None, 45, min_uniq=1, mask=hasK | hasD); kd = kd + pick(o, z, None, 105, min_uniq=1, mask=~(hasK | hasD))
        for k, p in (("base", base), ("cptq", q), ("kd30", kd)):
            out.setdefault(k, []).append(int(z["rank"][p].min()))
        if lab == "full": print(tag, f"K/DST share: near97 150 K {hasK[base].mean():.2f} DST {hasD[base].mean():.2f} either {(hasK | hasD)[base].mean():.2f} | real top-100 K {hasK[top100].mean():.2f} DST {hasD[top100].mean():.2f} either {(hasK | hasD)[top100].mean():.2f} | winner K {hasK[top100[0]]} DST {hasD[top100[0]]} cpt {cp[top100[0]]}", flush=True)
    for k, v in out.items(): print(tag, k, "best real rank full + 4 blocks", v, "median", int(np.median(v)), flush=True)
