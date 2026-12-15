"""Q490 sizing: add the Thu-Mon $3 20-max room as a second home for the Sun-Mon t3x4+8 20, sampled jointly with Sun-Mon (paired by date, seed, draw; q490s.pkl).
Main props t3x4+8 from q449f.pkl. B in $60 units, 18 Sundays, worlds lab/half/none (multiplier shrunk toward .87 as q449). Fixed sizing and ladder:30:50 on main."""
import os, numpy as np, pandas as pd
rng = np.random.default_rng(490)
m = pd.read_pickle("/home/user/q182/q449f.pkl"); m = m[(m.kind == "main") & (m.plan == "t3x4+8") & m.yr.isin(["2024", "2025"])]
MS = [(h.prize / h.cost).values for _, h in m.groupby(["date", "seed", "draw"])]; MU_M = np.mean(np.concatenate(MS))
j = pd.read_pickle("/home/user/q182/q490s.pkl"); j = j[j.yr.isin(["2024", "2025"])]; j["m"] = j.prize / j.cost
p = j.pivot_table(index=["date", "seed", "draw"], columns="room", values="m").dropna(); P = p[["sunmon", "thumon"]].values
MU_S, MU_T = P.mean(0); print(f"main mult {MU_M:.2f} ({len(MS)} Sundays); paired SM {MU_S:.2f} TM {MU_T:.2f} n {len(P)} corr {np.corrcoef(P.T)[0,1]:.2f}")
def season(world, mainrule, tm, B):
    w = {"lab": 1, "half": .5, "none": 0}[world]; sc = lambda mu: 1 + (.87 / mu - 1) * (1 - w)
    b = float(B); lo = b
    for t in range(18):
        R = 1 if mainrule == "1" else (1 if b < 30 else (2 if b < 50 else 3))
        mm = MS[rng.integers(len(MS))] * sc(MU_M); R = int(min(R, len(mm), b)); pay = mm[rng.choice(len(mm), R, replace=False)].sum() if R else 0; b += pay - R
        s, th = P[rng.integers(len(P))]; s *= sc(MU_S); th *= sc(MU_T)
        if b >= 1: b += s - 1
        if tm and b >= 1: b += th - 1
        lo = min(lo, b)
    return np.log(max(b, 1e-3) / B) / 18, lo <= B / 2, b < B
for B in (25, 50):
    for world in ("lab", "half", "none"):
        for mr in ("1", "ladder"):
            for tm in (0, 1):
                r = np.array([season(world, mr, tm, B) for _ in range(20000)])
                print(f"B {B} {world:4s} main {mr:6s} {'SM+TM' if tm else 'SM   '}: growth/Sunday {np.mean(r[:,0])*100:+.2f}%  P(-50%) {r[:,1].mean():.3f}  P(end<start) {r[:,2].mean():.3f}")
