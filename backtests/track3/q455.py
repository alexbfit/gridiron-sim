"""Q455 lab-to-live transfer. t3x4+8 (kept-50 #1-3 x4 + #4-11, k3 + 35%) on
(a) 2026 wk 3-13 live pools (seeds 7/11/13, stored live matrix, DK points via apply_real_points) in the real Millionaire (bars.json knots);
(b) 2024-25 T3-75 labs on props means (genlab avg pools seeds 7/11/13 x draw sets ss/ss2/ss3 rescaled to the props mean), real Millys.
Metric: mean field percentile of the 20 entries (piecewise-linear over median/top10/top1/top0.1/first knots in both cases) and top-1% count."""
import os, sys, glob, pickle, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import *  # noqa
sys.path.insert(0, "/home/user/gridiron-sim/backtests/harness"); import lib as hl
def pctf(kn):  # kn: median, top10, top1, top01, first
    xs = [kn[0] - 60, kn[0], kn[1], kn[2], kn[3], kn[4]]; ys = [0, 50, 90, 99, 99.9, 100]
    return lambda a: np.interp(a, xs, ys)
def p20(L, A, M):
    T = tot(L, M); k3 = T.mean(0) + 3 * T.std(0); kept = select(L, k3, 50); ka = A[kept]
    return np.r_[np.repeat(ka[:3], 4), ka[3:11]]
LV = []
for W in range(3, 14):
    if W not in BARS: continue
    b, P, M = week(W)
    try: hl.apply_real_points(W, P)
    except Exception as ex: print("no real points", W, ex)
    bb = BARS[W]; f = pctf([bb["median"], bb["top10"], bb["top1"], bb["top01"], bb["first"]])
    for s in SEEDS:
        try: L = live(W, s, M)
        except FileNotFoundError: continue
        x = p20(L, act(L, P), M); LV.append((W, s, float(f(x).mean()), int((x >= bb["top1"]).sum()), float(x.max() >= bb["top01"])))
lv = np.array([r[2:] for r in LV])
print(f"2026 LIVE (n {len(lv)} week-seeds): mean pct {lv[:,0].mean():.2f}, top-1% per slate {lv[:,1].mean():.3f}, any top-0.1% {lv[:,2].mean():.3f}")
for W in range(3, 14):
    r = [x for x in LV if x[0] == W]
    if r: print(f"  wk{W}: pct {np.mean([x[2] for x in r]):.1f}  top1% {sum(x[3] for x in r)}")
LD = "/home/user/t375labs"; DD = "/home/user/draws/t375"; GD = "/home/user/gridiron-sim/backtests/track3/gen/lab"
lab = {}
for fl in sorted(glob.glob(f"{LD}/lab_*.pkl")):
    l = pickle.load(open(fl, "rb")); cid = int(l["cid"]); pts = np.asarray(l["pts"]); n = len(pts)
    kn = [np.quantile(pts, .5), np.quantile(pts, .9), l["top1"], l["top01"], l["first"]]; f = pctf(kn)
    ids = list(l["P"]); z = np.load(f"{DD}/draws_{cid}.npz"); col = {i: k for k, i in enumerate(z["ids"])}
    pm = {i: float(np.mean(l["X"][i]["props"])) for i in ids}
    Ms = {"d1": {i: np.asarray(l["X"][i]["props"], float) for i in ids}}
    for t in ("ss2", "ss3"):
        Ms[t] = {i: z[t][:, col[i]] * (pm[i] / max(float(z[t][:, col[i]].mean()), .1)) for i in ids}
    Pl = {i: dict(l["P"][i], act=l["P"][i].get("act_fix", l["P"][i]["act"])) for i in ids}
    for s in (7, 11, 13):
        g = f"{GD}/genlab_{cid}_{s}_400_avg.pkl"
        if not os.path.exists(g): continue
        L = [tuple(c) for c in pickle.load(open(g, "rb"))["cands"] if all(i in Pl for i in c)]; A = act(L, Pl)
        for t, MM in Ms.items():
            x = p20(L, A, MM); lab[(cid, str(l["date"])[:4], s, t)] = (float(f(x).mean()), int((x >= l["top1"]).sum()), float(x.max() >= l["top01"]))
for yr in ("2024", "2025"):
    v = np.array([lab[k] for k in lab if k[1] == yr]); print(f"LAB {yr} props (n {len(v)}): mean pct {v[:,0].mean():.2f}, top-1% per slate {v[:,1].mean():.3f}, any top-0.1% {v[:,2].mean():.3f}")
# where does 2026's 11-slate mean fall among 11-slate means drawn from the lab (resample slates, one seed x draw set each)?
NW = len({x[0] for x in LV}); rng = np.random.default_rng(0); V = np.array(list(lab.values())); keys = list(lab); cids = sorted({k[0] for k in keys})
by = {c: np.array([lab[k] for k in keys if k[0] == c]) for c in cids}
sim = np.array([[by[c][rng.integers(len(by[c]))] for c in rng.choice(cids, NW)] for _ in range(20000)]).mean(1)
lvw = np.array([[np.mean([x[2] for x in LV if x[0] == W]), np.mean([x[3] for x in LV if x[0] == W])] for W in range(3, 14) if W in BARS]).mean(0)
for k, nm in ((0, "mean pct"), (1, "top-1%/slate")):
    print(f"2026 {nm} {lvw[k]:.3f} vs lab 11-slate dist: mean {sim[:,k].mean():.3f}, 5-95% [{np.quantile(sim[:,k],.05):.3f}, {np.quantile(sim[:,k],.95):.3f}], 2026 at lab pctile {np.mean(sim[:,k] < lvw[k])*100:.0f}")
pickle.dump(dict(live=LV, lab=lab), open("/home/user/q455.pkl", "wb"))
