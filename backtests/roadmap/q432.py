"""Q432: Bayesian live clock vs fixed Q405 sizing vs stop-only Q407 in simulated 18-Sunday seasons. Data: q424_props (main $3 20-max rooms, t3x4+8, 5 seeds).
Worlds: lab, half edge, no edge (q424q shift null: pct shifted, multiples scaled toward .87). Sunday = one lab (date, seed) with its rooms (up to R played, without replacement).
Posterior on the percentile edge e: prior N(.086, .04^2) (props lab), per-Sunday mean pct ~ N(.5 + e, .19^2) when at least one room is played.
Bayes rule: rooms = 3 if E[e] >= .06, 2 if >= .03, 1 if P(e > 0) >= .25, else 0 (stop). Fixed: 3 rooms. Stop-only: 3 rooms until Q424 pct rule (<.45 @4, <.49 @8, <.52 @16) or Q407 ROI rule (<-37% @4, -18% @8, -4% @16) fires, then 0."""
import os, math, numpy as np, pandas as pd
df = pd.read_pickle("/home/user/q182/q424_props.pkl"); df["key"] = df.date + "_" + df.seed.astype(str)
SUN = [(g.mp.values, g.m.values) for _, g in df.groupby("key") if len(g) >= 3]; e0 = df.mp.mean() - .5; mu = df.m.mean(); rng = np.random.default_rng(432)
W = {"lab": (0, 1.0), "half": (e0 / 2, (1 + (.87 / mu - 1) / 2)), "none": (e0, .87 / mu)}
PCT = {4: .45, 8: .49, 16: .52}; ROI = {4: -.37, 8: -.18, 16: -.04}
def season(world, rule, B):
    sh, sc = W[world]; b = float(B); lo = b; n = 0; S1 = 0.0; P_ = C_ = 0.0; stop = False; m0, v0 = .086, float(os.environ.get("PSD", ".04")) ** 2; m, v = m0, v0
    for t in range(18):
        mp, mm = SUN[rng.integers(len(SUN))]; mp = mp - sh; mm = mm * sc
        if rule == "fixed": R = 3
        elif rule == "stop": R = 0 if stop else 3
        else: R = 3 if m >= .06 else (2 if m >= .03 else (1 if 1 - .5 * (1 + math.erf(-m / np.sqrt(2 * v))) >= .25 else 0))
        R = int(min(R, b, len(mm)))
        if R <= 0: continue
        ix = rng.choice(len(mm), R, replace=False); pay = mm[ix].sum(); b += pay - R; lo = min(lo, b); P_ += pay; C_ += R
        obs = mp[ix].mean(); n += 1; S1 += obs; vv = 1 / (1 / v + 1 / .19 ** 2); m = vv * (m / v + (obs - .5) / .19 ** 2); v = vv
        if rule == "stop" and n in PCT and (S1 / n < PCT[n] or P_ / C_ - 1 < ROI[n]): stop = True
    return np.log(max(b, 1e-3) / B) / 18, b / B, lo <= B / 2, C_
for B in (25, 50):
    for world in ("lab", "half", "none"):
        out = []
        for rule in ("fixed", "stop", "bayes"):
            R = np.array([season(world, rule, B) for _ in range(6000)]); out.append(f"{rule}: growth {R[:,0].mean():+.2%}, median final x{np.median(R[:,1]):.2f}, p10 x{np.quantile(R[:,1], .1):.2f}, P(-50%) {R[:,2].mean():.3f}, rooms/season {R[:,3].mean():.0f}")
        print(f"B {B} {world:4}: " + " | ".join(out))
