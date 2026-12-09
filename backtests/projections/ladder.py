import numpy as np, pandas as pd, sys
from scipy.stats import gamma
from scipy.optimize import minimize
sys.path.insert(0, "/home/user/gridiron-sim/jobs"); import props as P
ALT_DEVIG = 0.93
def surv_points(lad):
    """lad: list of (point, label, implied, book, is_alt) -> sorted (point, p_over) using median across books."""
    by = {}
    pairs = {}
    for pt, lab, imp, bk, alt in lad:
        pairs.setdefault((pt, bk), {})[lab] = imp
    for (pt, bk), d in pairs.items():
        if "Over" in d and "Under" in d: p = d["Over"] / (d["Over"] + d["Under"])
        elif "Over" in d: p = d["Over"] * ALT_DEVIG if d["Over"] > .5 else d["Over"] * ALT_DEVIG  # one-sided
        else: p = 1 - d["Under"] * ALT_DEVIG
        by.setdefault(pt, []).append(p)
    pts = sorted(by)
    return np.array(pts), np.array([np.median(by[p]) for p in pts])
lg = lambda p: np.log(np.clip(p, 1e-3, 1 - 1e-3) / (1 - np.clip(p, 1e-3, 1 - 1e-3)))
def fit_gamma(pts, ps, med_line=None):
    """fit gamma (shape k, scale th) to survival P(X > pt). Returns (mean, sf function)."""
    if len(pts) == 0: return None
    m0 = med_line if med_line else pts[np.argmin(abs(ps - .5))]
    def loss(v):
        k, th = np.exp(v)
        return np.sum((lg(gamma.sf(pts, k, scale=th)) - lg(ps)) ** 2) + 0.05 * (v[0] - np.log(2.5)) ** 2
    best = minimize(loss, [np.log(2.5), np.log(max(m0, 1) / 2.5)], method="Nelder-Mead", options=dict(xatol=1e-3, fatol=1e-4, maxiter=300))
    k, th = np.exp(best.x)
    return k * th, (lambda x, k=k, th=th: gamma.sf(x, k, scale=th)), k, th
def feats(lines, td, ladders):
    out = {}
    for m in ("player_pass_yds", "player_rush_yds", "player_reception_yds"):
        if m in ladders:
            pts, ps = surv_points(ladders[m])
            r = fit_gamma(pts, ps, lines.get(m))
            if r:
                mean, sf, k, th = r
                out[m + "_gmean"] = mean
                out[m + "_nlad"] = len(pts)
                out[m + "_p100"] = sf(99.5) if m != "player_pass_yds" else sf(299.5)
    if "player_receptions" in ladders:
        pts, ps = surv_points(ladders["player_receptions"])
        if len(pts) >= 2:
            lam = minimize(lambda v: np.sum((lg(np.array([P._pois_sf(np.exp(v[0]), p) for p in pts])) - lg(ps)) ** 2), [np.log(max(lines.get("player_receptions", 3), .5))], method="Nelder-Mead").x[0]
            out["rec_lam_lad"] = float(np.exp(lam))
    return out
