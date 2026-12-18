"""New field-odds core (lab copy; goes into jobs/contest_sim.py)."""
import numpy as np
from math import gamma, lgamma
TAIL_K, TAIL_SHAPE = 50, 1.10

def _prize_table(pay, rmax=80, step=.25):
    """E[prize | expected entries ahead r] with a Poisson count ahead, on a grid of r."""
    grid = np.arange(0, rmax + step, step); ks = np.arange(0, 3 * rmax)
    logf = np.cumsum(np.r_[0.0, np.log(np.arange(1, len(ks)))]); pk = pay(ks + 1.0)
    with np.errstate(divide="ignore"):
        pm = np.exp(ks[None, :] * np.log(np.maximum(grid[:, None], 1e-300)) - grid[:, None] - logf[None, :])
    pm[0] = 0; pm[0, 0] = 1
    return grid, pm @ pk

def odds_core(C, scen_totals, entries, pay):
    """C: cands x D totals. scen_totals: list of callables dr -> (m x len(dr)) field totals; scenario s plays draws s::S.
    Returns dict of per-candidate arrays: finish_pct, p_top1pct, p_top01, p_top10, p_first, e_prize."""
    nc, D = C.shape; S = len(scen_totals); acc = {x: np.zeros(nc) for x in ("finish_pct", "p_top1pct", "p_top01", "p_top10", "p_first", "e_prize")}
    grid, ptab = _prize_table(pay); gk = gamma(1 + 1 / TAIL_SHAPE); k9 = np.arange(10); lf9 = np.array([lgamma(k + 1) for k in k9])
    for s, tot in enumerate(scen_totals):
        alld = np.arange(s, D, S)
        for a0 in range(0, len(alld), 250):
            dr = alld[a0:a0 + 250]; F = np.sort(tot(dr), axis=0); m = F.shape[0]; k = min(TAIL_K, max(2, m // 20))
            u = F[m - k - 1]; beta = np.maximum(F[m - k:].mean(0) - u, 1e-3) / gk
            for j, dj in enumerate(dr):
                t = C[:, dj]; cnt = m - np.searchsorted(F[:, j], t, side="right")
                r = np.where(cnt >= k, cnt * entries / m, k * (entries / m) * np.exp(-(np.maximum(t - u[j], 0) / beta[j]) ** TAIL_SHAPE))
                acc["finish_pct"] += 1 - np.minimum(r, entries) / entries; acc["p_top1pct"] += r < .01 * entries; acc["p_top01"] += r < .001 * entries
                rr = np.maximum(r, 1e-12)
                acc["p_top10"] += np.where(r < 60, np.exp(k9[None, :] * np.log(rr[:, None]) - rr[:, None] - lf9[None, :]).sum(1), 0.0)
                acc["p_first"] += np.exp(-r)
                acc["e_prize"] += np.where(r < grid[-1], np.interp(r, grid, ptab), pay(np.floor(r) + 1))
    return {x: v / D for x, v in acc.items()}

def exact_odds(ahead, n, pay):
    """Truth against a real field: ahead = cands x D exact counts of real entries ahead."""
    return dict(finish_pct=1 - ahead.mean(1) / n, p_top1pct=(ahead < .01 * n).mean(1), p_top01=(ahead < .001 * n).mean(1),
                p_top10=(ahead < 10).mean(1), p_first=(ahead < 1).mean(1), e_prize=pay(ahead + 1.0).mean(1))
