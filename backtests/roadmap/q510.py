"""Q510: a Milly slice (1-3 p999 entries) inside the ~$120 Sunday. Per (date, seed, draw): PA t3x4+8 p999 prize (q508, $60), Milly prize of the p999 #1..#k entries (q505m, $20 each), Sun-Mon k3 ppfix ($60, q490s, independent Sunday).
Plans: A PA20+SM20 ($120); B PA20+Milly3 ($120); C PA13 (#1-#13 of t3x4+8 order)+Milly1+SM20 ($119); D PA20+SM20+Milly1 ($140). Season = 18 Sundays, B $1,500, 20k seasons, per year and pooled.
Reports P(any single payout >= $10K / $25K / $100K), growth, P(-50%), and the realized Milly hits behind them."""
import numpy as np, pandas as pd
from q279 import board, prize, d
rng = np.random.default_rng(510)
P = pd.read_pickle("/home/user/q182/q508.pkl"); P = P[(P.arm == "p999") & (P.n >= 100000) & P.yr.isin(["2024", "2025"])]
M = pd.read_pickle("/home/user/q182/q505m.pkl"); M = M[(M.arm == "p999_c0.35") & (M.n >= 100000) & M.yr.isin(["2024", "2025"])]
M = M[M.cid.map(lambda c: float(d[d.contest_id == c].entry_fee.iloc[0])) == 20]
BC = {}
def mil(r, k):
    if r.cid not in BC: BC[r.cid] = board(r.cid)
    pts, pay = BC[r.cid]; a = r.a[[0, 1, 2][:k]]; return prize(a, pts, pay)
M["m1"] = M.apply(lambda r: mil(r, 3), axis=1)
print("Milly p999 #1-#3 realized payouts >= $1K:", sorted([round(x) for v in M.m1 for x in v if x >= 1000], reverse=True), f"of {3 * len(M)} entries")
def pa_k(r, k):  # first k entries of the t3x4+8 order on the PA board
    if ("pa", r.cid, r.n) not in BC:
        me = d[d.contest_id == r.cid]; rooms = d[(d.slate_id == me.slate_id.iloc[0]) & (d.max_per_user == 20) & (d.entry_fee == 3)]
        BC[("pa", r.cid, r.n)] = [b for b in (board(c) for c in rooms.contest_id) if len(b[0]) == r.n][0]
    pts, pay = BC[("pa", r.cid, r.n)]; return prize(r.a[:k], pts, pay)
P["p20"] = P.apply(lambda r: pa_k(r, 20), axis=1); P["p13"] = P.apply(lambda r: pa_k(r, 13), axis=1)
J = P.merge(M[["date", "seed", "draw", "m1"]], on=["date", "seed", "draw"], how="inner")
S = pd.read_pickle("/home/user/q182/q490s.pkl"); S = S[(S.room == "sunmon") & S.yr.isin(["2024", "2025"])]
print(f"paired PA+Milly Sundays {len(J)} ({J.yr.value_counts().to_dict()})")
PLANS = {"A PA20+SM": (20, 0, 1), "B PA20+Mil3": (20, 3, 0), "C PA13+Mil1+SM": (13, 1, 1), "D PA20+SM+Mil1": (20, 1, 1)}
for yr in ("2024", "2025", "pooled"):
    j = J if yr == "pooled" else J[J.yr == yr]; s = S if yr == "pooled" else S[S.yr == yr]
    for name, (npa, nm, sm) in PLANS.items():
        rows = []
        for _ in range(20000):
            b = 1500.; lo = b; mx = 0.
            for t in range(18):
                r = j.iloc[rng.integers(len(j))]; pays = list(r.p20 if npa == 20 else r.p13) + list(r.m1[:nm])
                cost = 3 * npa + 20 * nm
                if sm: x = s.iloc[rng.integers(len(s))]; pays.append(x.prize); cost += 60   # SM: the room's total (max single payout is small)
                b += sum(pays) - cost; lo = min(lo, b); mx = max(mx, max(pays))
            rows.append((mx, np.log(max(b, 1) / 1500) / 18, lo <= 750))
        R = np.array(rows)
        print(f"{yr:6s} {name:16s} P(hit>=10K) {np.mean(R[:,0] >= 1e4):.3f} >=25K {np.mean(R[:,0] >= 2.5e4):.3f} >=100K {np.mean(R[:,0] >= 1e5):.4f} | growth {R[:,1].mean()*100:+.2f}%/Sun P(-50%) {R[:,2].mean():.3f}")
