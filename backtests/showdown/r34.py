"""Round 34: win% and top-0.1% rate vs a calibrated field (T 4, unspent-salary b 1.0), as ranking keys.
Compare with near97 (+copies<=5) on both real labs, full + 4 blocks, 150 entries, min-uniq 1."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import replay, rules as R
from select_lab import pick
from near28 import near_multi
CAP = 50000
def fieldstats(X, L, z, T, b, N, seed=7, chunk=4000):
    lg = (z["mean"] - z["mean"].max()) / T - (CAP - z["sal"]) / 1000 * b
    pf = np.exp(lg - lg.max()); pf /= pf.sum()
    cnt = np.bincount(np.random.default_rng(seed).choice(len(L), size=N, p=pf), minlength=len(L)).astype(np.float32)
    ks = np.nonzero(cnt)[0]; w = cnt[ks]; FS = replay.lscores(X, L[ks]); S = X.shape[0]
    fmax = FS.max(1); ntop = (FS == fmax[:, None]) @ w
    o = np.argsort(-FS, axis=1); cw = np.cumsum(w[o], axis=1); pos = (cw >= .001 * w.sum()).argmax(1); q01 = FS[np.arange(S), o[np.arange(S), pos]]
    win = np.zeros(len(L), np.float32); t01 = np.zeros(len(L), np.float32)
    for a in range(0, len(L), chunk):
        Tm = replay.lscores(X, L[a:a + chunk])
        win[a:a + chunk] = ((Tm > fmax[:, None]) + (Tm == fmax[:, None]) / (ntop[:, None] + 1)).mean(0)
        t01[a:a + chunk] = (Tm >= q01[:, None]).mean(0)
    return win, t01, pf * N
def main():
  for tag in ("2026-12-03", "2026-12-07"):
    z = R.load(tag); pl, X = replay.load_inputs(tag); X = X[:10000]; rc = z["real_copies"]; N = int(rc.sum()); mc = z["model_copies"]; agg = {}
    for lab, XX in [("full", X)] + [(f"b{k + 1}", X[k * 2500:(k + 1) * 2500]) for k in range(4)]:
        nr, _ = near_multi(XX, z["L"], fracs=(.97,)); n97 = nr[.97].astype(float)
        win, t01, cc = fieldstats(XX, z["L"], z, 4.0, 1.0, N)
        rules = {"near97 cap5": (np.lexsort((-z["mean"], -n97)), mc <= 5),
                 "near97 tb win": (np.lexsort((-win, -n97)), None),
                 "win_cal": (np.lexsort((-n97, -win)), None),
                 "win_cal cap5": (np.lexsort((-n97, -win)), mc <= 5),
                 "t01_cal": (np.lexsort((-n97, -t01)), None),
                 "t01_cal cap5": (np.lexsort((-n97, -t01)), mc <= 5)}
        for on, (o, m) in rules.items():
            p = np.array(pick(o, z, None, 150, min_uniq=1, mask=m)); r = z["rank"][p]; j = p[np.argmin(r)]
            agg.setdefault(on, []).append((int(r.min()), float(rc[p].mean()), int(rc[j])))
        print(tag, lab, "done", flush=True)
    for k, v in agg.items():
        v = np.array(v); print(tag, f"{k:16} best {v[:, 0].astype(int).tolist()} median {int(np.median(v[:, 0]))} | copies/pick {v[:, 1].mean():.1f} | on best {v[:, 2].astype(int).tolist()}", flush=True)

if __name__ == "__main__":
    main()
