"""Q63: realistic DK Showdown pricing. Least-squares fit of salary ~ proj + position offsets on the 12/3 + 12/7 DK sheets (46
players), residual noise, DK-style rounding to $200 and clipping. price(pls, seed) -> {k: salary}."""
import numpy as np, replay
POS = ("QB", "RB", "WR", "TE", "K", "DST")
def _fit():
    rows, y = [], []
    for t in ("2026-12-03", "2026-12-07"):
        pl, _ = replay.load_inputs(t)
        for p in pl: rows.append([p["proj"]] + [float(p["pos"] == q) for q in POS]); y.append(p["sal"])
    A, y = np.array(rows), np.array(y, float); b, *_ = np.linalg.lstsq(A, y, rcond=None); res = y - A @ b
    return b, res.std()
B, SD = _fit()
def price(pls, seed):
    rng = np.random.default_rng(seed); out = {}
    for k, p in enumerate(pls):
        s = B[0] * p["proj"] + B[1 + POS.index(p["pos"])] + rng.normal(0, SD)
        out[k] = int(np.clip(round(s / 200) * 200, 200, 12000))
    return out
if __name__ == "__main__": print("coef per proj point %.0f, offsets %s, resid sd %.0f" % (B[0], dict(zip(POS, B[1:].round(0))), SD))
