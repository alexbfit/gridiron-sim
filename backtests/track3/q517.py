"""Q517: a top-end metric with power. On the live avg pools (seeds 7/11/13/17/19) of the 32 T3-75 main labs (2024-25):
 (a) PA top-10 coverage (24 slates with a PA room), (b) Milly top-0.01% / 0.1% coverage (lab['pts']), (c) pool best - PA 10th,
 (d) pool best - Milly 0.01% line, (e) pool best - hindsight optimum (MILP on actual points under the builder's own rules).
For each: seed-swap sd (pairs of seeds on the same slate) and the 5-seed paired MDE = 2.8 x sd_pair / sqrt(5 x S)."""
import os, sys, glob, pickle, itertools, numpy as np, pandas as pd
from scipy.optimize import milp, LinearConstraint, Bounds
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import act  # noqa
LD, GD = "/home/user/t375labs", "/home/user/gridiron-sim/backtests/track3/gen/lab"
d = pd.read_csv("/home/user/lb/contests_index.csv", dtype={"contest_id": str})
pa = d[(d.game_type == "Classic") & d.slate_name.str.contains("Main") & d.name.str.contains("Play-Action")].sort_values("entries").groupby("date").tail(1).set_index("date")
def hindsight(P, a):
    ids = [i for i in P if (P[i].get("status") or "").upper() not in ("O", "OUT", "IR", "D") and P[i]["salary"]]
    n = len(ids); pos = np.array([P[i]["pos"] for i in ids]); sal = np.array([float(P[i]["salary"]) for i in ids]); team = np.array([P[i]["team"] for i in ids])
    opp = np.array([P[i]["opp"] for i in ids]); game = np.array([P[i]["game"] for i in ids]); y = np.array([a[i] for i in ids])
    R = [np.ones(n), sal] + [(pos == p).astype(float) for p in ("QB", "RB", "WR", "TE", "DST")]; rl = [9, 0, 1, 2, 3, 1, 1]; rh = [9, 50000, 1, 3, 4, 1, 1]
    for g in set(game): R.append((game == g).astype(float)); rl.append(0); rh.append(8)
    for q in np.nonzero(pos == "QB")[0]:
        e = (np.arange(n) == q).astype(float)
        R.append(-2.0 * e + ((team == team[q]) & np.isin(pos, ["WR", "TE"]))); rl.append(0); rh.append(np.inf)
        R.append(-1.0 * e + ((team == opp[q]) & np.isin(pos, ["RB", "WR", "TE"]))); rl.append(0); rh.append(np.inf)
        R.append(1.0 * ((team == team[q]) & (pos == "RB")) + 3.0 * e); rl.append(-np.inf); rh.append(3)
    for dd in np.nonzero(pos == "DST")[0]:
        R.append(1.0 * ((team == opp[dd]) & (pos != "DST")) + 8.0 * (np.arange(n) == dd)); rl.append(-np.inf); rh.append(8)
    r = milp(-y, constraints=LinearConstraint(np.array(R), rl, rh), integrality=np.ones(n), bounds=Bounds(0, 1)); return float(-r.fun)
rows = []
for fl in sorted(glob.glob(f"{LD}/lab_*.pkl")):
    l = pickle.load(open(fl, "rb")); cid = int(l["cid"]); dt = str(l["date"])[:10]; pts = np.sort(np.asarray(l["pts"]))[::-1]
    m001 = pts[max(0, int(len(pts) * 1e-4) - 1)]; m01 = l["top01"]
    p10 = None
    if dt in pa.index and os.path.exists(f"/home/user/lb/pa/contest_{pa.loc[dt, 'contest_id']}.npz"):
        z = np.sort(np.load(f"/home/user/lb/pa/contest_{pa.loc[dt, 'contest_id']}.npz")["pts"])[::-1]; p10 = z[9]
    Pl = {i: dict(l["P"][i], act=l["P"][i].get("act_fix", l["P"][i]["act"])) for i in l["P"]}
    H = hindsight(Pl, {i: Pl[i]["act"] or 0 for i in Pl})
    for s in (7, 11, 13, 17, 19):
        g = f"{GD}/genlab_{cid}_{s}_400_avg.pkl"
        if not os.path.exists(g): continue
        L = [tuple(c) for c in pickle.load(open(g, "rb"))["cands"] if all(i in Pl for i in c)]; A = act(L, Pl); b = A.max()
        rows.append(dict(cid=cid, yr=dt[:4], seed=s, best=b, H=H, gapH=b - H, m001=b - m001, cov001=int(b >= m001), cov01=int(b >= m01), gap10=(b - p10) if p10 else np.nan, cov10=int(b >= p10) if p10 else np.nan))
    print(cid, f"H {H:.1f} first {l['first']:.1f}", flush=True)
R = pd.DataFrame(rows); R.to_pickle("/home/user/q517.pkl")
print(f"hindsight optimum vs Milly 1st: median {np.median(R.groupby('cid').H.first() - [pickle.load(open(f'{LD}/lab_{c}.pkl','rb'))['first'] for c in R.groupby('cid').H.first().index]):+.1f}")
for m in ("gapH", "m001", "gap10", "cov001", "cov01", "cov10"):
    x = R.dropna(subset=[m]); S = x.cid.nunique()
    pdiff = [a - b for _, g in x.groupby("cid") for a, b in itertools.combinations(g[m].values, 2)]
    sdp = np.std(pdiff, ddof=1); mde = 2.8 * sdp / np.sqrt(5 * S)
    print(f"{m:7s} slates {S}: mean {x[m].mean():+.3f}  between-slate sd {x.groupby('cid')[m].mean().std():.3f}  seed-swap sd {sdp:.3f}  5-seed MDE {mde:.3f}  (MDE / sd-of-metric {mde / max(x[m].std(), 1e-9):.2f})")
