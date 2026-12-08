"""Round 10: fit the Showdown field model (softmax temperature + unspent-salary penalty) on one contest's REAL ownership,
then rank the other contest's lineups against the fitted field (win and top-1% rates), 150 entries, min-uniq 1."""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import rules as R, replay
from select_lab import pick
CAP = 50000
def model_own(z, T, pen):
    lg = (z["mean"] - z["mean"].max()) / T - (CAP - z["sal"]) / 1000 * pen; pf = np.exp(lg - lg.max()); pf /= pf.sum()
    n = len(z["names"]); cpt = np.bincount(z["L"][:, 0], weights=pf, minlength=n)
    flex = sum(np.bincount(z["L"][:, k], weights=pf, minlength=n) for k in range(1, 6))
    return pf, cpt, flex
def err(z, T, pen):
    _, c, f = model_own(z, T, pen); own = z["meta"]["own"]
    rc = np.array([own.get(f"{n}|CPT", 0) for n in z["names"]]); rf = np.array([own.get(f"{n}|FLEX", 0) for n in z["names"]])
    return float(np.abs(c - rc).sum() + np.abs(f - rf).sum())
GRID = [(T, pen) for T in (1, 2, 3, 4, 6, 8, 12) for pen in (0, 0.1, 0.25, 0.5, 1.0)]
labs = {t: R.load(t) for t in ("2026-12-03", "2026-12-07")}
for fit, test in (("2026-12-03", "2026-12-07"), ("2026-12-07", "2026-12-03")):
    e = {g: err(labs[fit], *g) for g in GRID}; Tb, pb = min(e, key=e.get)
    print(f"fit on {fit}: best T {Tb} pen {pb} (abs own err {e[(Tb, pb)]:.2f}; live T4/0.25 = {e[(4, 0.25)]:.2f}); on {test}: {err(labs[test], Tb, pb):.2f} vs live {err(labs[test], 4, 0.25):.2f}")
    z = labs[test]; pl, X = replay.load_inputs(test); X = X[:10000]; L = z["L"]
    pf, _, _ = model_own(z, Tb, pb); N = len(z["fpts"])
    samp = np.bincount(np.random.default_rng(7).choice(len(L), size=N, p=pf), minlength=len(L)); ks = np.nonzero(samp)[0]; w = samp[ks]
    FS = replay.lscores(X, L[ks]); fmax = FS.max(1); o = np.argsort(-FS, axis=1); cw = np.cumsum(w[o], axis=1)
    q1 = FS[np.arange(len(FS)), o[np.arange(len(FS)), (cw >= .01 * w.sum()).argmax(1)]]; del FS, o, cw
    win = np.zeros(len(L), np.float32); t1 = np.zeros(len(L), np.float32)
    for a in range(0, len(L), 4000):
        T_ = replay.lscores(X, L[a:a + 4000]); win[a:a + 4000] = (T_ > fmax[:, None]).mean(0); t1[a:a + 4000] = (T_ >= q1[:, None]).mean(0)
    for nm, key in (("win vs fitted field", win), ("top-1% vs fitted field", t1), ("win vs live field (R1)", z["win_model"]), ("top-1% vs live field (R1)", z["t1_model"])):
        g = R.grade(z, pick(np.lexsort((-z["mean"], -key)), z, None, 150, min_uniq=1)); print(f"   {test} {nm:26} best {g['best']:>5} top1% {g['top1']}")
