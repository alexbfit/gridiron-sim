"""Shared game-pace factor (R118/R119): real opponents' fantasy-point residuals correlate ~0.22 (nflverse 2024-25, 2026 pools 0.24),
the sims 0.05-0.16. x' = x * exp(b f - b^2/2) for every QB/RB/WR/TE/K draw in the game, f ~ N(0,1) per draw (mean kept);
b found by bisection so corr(team A offense, team B offense) reaches the target."""
import numpy as np
def apply(X, pl, target=0.22, seed=0, idx=None):
    idx = list(range(len(pl))) if idx is None else idx
    teams = sorted({pl[i]["team"] for i in idx}); off = [i for i in idx if pl[i]["pos"] in ("QB", "RB", "WR", "TE", "K")]
    A = [i for i in off if pl[i]["team"] == teams[0] and pl[i]["pos"] != "K"]; B = [i for i in off if pl[i]["team"] == teams[1] and pl[i]["pos"] != "K"]
    f = np.random.default_rng(seed).standard_normal(X.shape[0]).astype(np.float32)
    def corr(b):
        m = np.exp(b * f - b * b / 2)[:, None]; return np.corrcoef((X[:, A] * m).sum(1), (X[:, B] * m).sum(1))[0, 1]
    c0 = corr(0.0)
    if c0 >= target: return X, 0.0, c0, c0
    lo, hi = 0.0, 1.0
    for _ in range(25):
        mid = (lo + hi) / 2
        if corr(mid) < target: lo = mid
        else: hi = mid
    b = (lo + hi) / 2; Y = X.copy(); Y[:, off] = X[:, off] * np.exp(b * f - b * b / 2)[:, None]; return Y, b, c0, corr(b)
