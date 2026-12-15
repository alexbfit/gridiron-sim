"""Q378: bankroll split across classic slate types under t3x4+8 (q310.pkl, seed 7, rank-order arm r_t3x4+8): main / Early Only / Afternoon Only $3 20-max rooms.
Rooms drawn WITHOUT replacement (k capped at the date's real room count). Season = 18 Sundays drawn (with replacement) from 2024-25 dates that have a main lab; each type's k rooms drawn with replacement from that date's rooms of that type (skipped if none).
Bankroll B in $60 units (one room of 20). Report mean and median log growth per Sunday, p10 final bankroll, P(ever <= 50%). Plus single-type Kelly fractions on room multiples."""
import numpy as np, pandas as pd, itertools
df = pd.concat([pd.read_pickle(f"/home/user/q182/q310_s{s}.pkl") for s in (7, 11)]); r = df[(df.arm == "r_t3x4+8") & (df.yr.isin(["2024", "2025"])) & (df.kind != "afternoon")].copy(); r["m"] = r.prize / r.cost
R = {k: g.groupby("date").m.apply(np.array).to_dict() for k, g in r.groupby("kind")}
import sys
HALF = len(sys.argv) > 1 and sys.argv[1] == "half"
if HALF:
    for k in R:
        mu = np.concatenate(list(R[k].values())).mean(); c = (1 + (mu - 1) / 2) / mu; R[k] = {d: v * c for d, v in R[k].items()}
dates = sorted(R["main"]); rng = np.random.default_rng(378)
for k, d in R.items():
    allm = np.concatenate(list(d.values())); fs = np.linspace(0, .5, 101)
    g = [np.mean(np.log1p(f * (allm - 1))) for f in fs]; print(f"{k:9} rooms {len(allm)} mean mult {allm.mean():.2f} median {np.median(allm):.2f} | room-level Kelly f* {fs[int(np.argmax(g))]:.3f} of bankroll per room")
def sim(B, ks, n=4000):
    G = []; dd = []; fin = []
    for _ in range(n):
        b = float(B); lo = b
        for _ in range(18):
            dt = dates[rng.integers(len(dates))]; pay = 0.0; cost = 0.0
            for kind, k in ks.items():
                rooms = R[kind].get(dt)
                if rooms is None or k == 0: continue
                k = int(min(k, b - cost)); 
                if k <= 0: continue
                k = min(k, len(rooms)); pay += rooms[rng.choice(len(rooms), size=k, replace=False)].sum(); cost += k
            b = b - cost + pay; lo = min(lo, b)
        G.append(np.log(max(b, 1e-3) / B) / 18); dd.append(lo <= B / 2); fin.append(b / B)
    return np.mean(G), np.median(G), np.quantile(fin, .1), np.mean(dd)
for B in (25, 50, 100):
    res = []
    for km, ke, ka in itertools.product(range(0, 7), range(0, 5), range(0, 3)):  # ka = Sun-Mon rooms
        if km + ke + ka == 0: continue
        m, md, p10, d50 = sim(B, {"main": km, "early": ke, "sunmon": ka}, 1500); res.append((md, m, p10, d50, km, ke, ka))
    res = [x for x in res]; ok = sorted([x for x in res if x[3] <= .10], key=lambda x: -x[1]); print(f"\nB {B} units ({'HALF edge' if HALF else 'lab edge'}): best by MEAN log growth with P(-50%) <= .10 (main / early / sunmon rooms per Sunday):")
    for md, m, p10, d50, km, ke, ka in ok[:5]: print(f"  {km} / {ke} / {ka}: median {md:+.2%}/Sunday, mean {m:+.2%}, p10 final x{p10:.2f}, P(-50%) {d50:.2f}")
    for km, ke, ka in [(2, 0, 0), (3, 0, 0), (2, 1, 0), (2, 1, 1), (3, 2, 1), (4, 2, 1)]:
        md, m, p10, d50, *_ = next(x for x in res if x[4:] == (km, ke, ka)); print(f"  ref {km} / {ke} / {ka}: median {md:+.2%}, mean {m:+.2%}, p10 x{p10:.2f}, P(-50%) {d50:.2f}")
