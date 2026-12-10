"""Q501: is the big-PA top end a generation or a selection problem? T3-75 main labs (32, 2024-25), the biggest same-date main-slate
Play-Action room (lb/pa npz: sorted pts + pay). Pools: genlab avg 400 at seeds 7/11/13/17/19; ranking on props means x draw sets d1/ss2/ss3.
Per (lab, seed, draw): does the 400 pool / kept 50 / entered 20 (t3x4+8) contain a lineup >= the room's 10th and 1st score? k3 rank of the best
pool lineup; best payout of the 20."""
import os, sys, glob, pickle, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import tot, act, select  # noqa
LD, DD, GD = "/home/user/t375labs", "/home/user/draws/t375", "/home/user/gridiron-sim/backtests/track3/gen/lab"
d = pd.read_csv("/home/user/lb/contests_index.csv", dtype={"contest_id": str})
pa = d[(d.game_type == "Classic") & d.slate_name.str.contains("Main") & d.name.str.contains("Play-Action")].sort_values("entries").groupby("date").tail(1).set_index("date")
rows = []
for fl in sorted(glob.glob(f"{LD}/lab_*.pkl")):
    l = pickle.load(open(fl, "rb")); cid = int(l["cid"]); dt = str(l["date"])[:10]
    if dt not in pa.index: continue
    pc = pa.loc[dt, "contest_id"]; f = f"/home/user/lb/pa/contest_{pc}.npz"
    if not os.path.exists(f): continue
    z = np.load(f); pts, pay = z["pts"], z["pay"]; o = np.argsort(-pts); pts, pay = pts[o], pay[o]
    p1, p10, p100 = pts[0], pts[9], pts[99]
    def payout(x): k = np.searchsorted(-pts, -x, side="left"); return float(pay[k]) if k < len(pay) else 0.0
    ids = list(l["P"]); dz = np.load(f"{DD}/draws_{cid}.npz"); col = {i: k for k, i in enumerate(dz["ids"])}
    pm = {i: float(np.mean(l["X"][i]["props"])) for i in ids}
    Ms = {"d1": {i: np.asarray(l["X"][i]["props"], float) for i in ids}}
    for t in ("ss2", "ss3"): Ms[t] = {i: dz[t][:, col[i]] * (pm[i] / max(float(dz[t][:, col[i]].mean()), .1)) for i in ids}
    Pl = {i: dict(l["P"][i], act=l["P"][i].get("act_fix", l["P"][i]["act"])) for i in ids}
    for s in (7, 11, 13, 17, 19):
        g = f"{GD}/genlab_{cid}_{s}_400_avg.pkl"
        if not os.path.exists(g): continue
        L = [tuple(c) for c in pickle.load(open(g, "rb"))["cands"] if all(i in Pl for i in c)]; A = act(L, Pl)
        for t, MM in Ms.items():
            T = tot(L, MM); k3 = T.mean(0) + 3 * T.std(0); rk = np.argsort(np.argsort(-k3)); kept = select(L, k3, 50); ka = A[kept]
            e20 = np.r_[np.repeat(ka[:3], 4), ka[3:11]]
            rows.append(dict(cid=cid, yr=dt[:4], seed=s, draw=t, n=len(L), p1=p1, p10=p10, p100=p100, pool_best=A.max(), k50_best=ka.max(), e20_best=e20.max(),
                             pool10=(A >= p10).sum(), pool1=(A >= p1).sum(), k50_10=(ka >= p10).sum(), e20_10=(e20 >= p10).sum(), e20_100=(e20 >= p100).sum(),
                             best_rank=int(rk[A.argmax()]), best_in_k50=int(A.argmax() in kept), pay20=float(sum(payout(x) for x in e20)), maxpay=max(payout(x) for x in e20)))
    print(cid, flush=True)
R = pd.DataFrame(rows); R.to_pickle("/home/user/q501.pkl")
print(f"\n{len(R)} lab-seed-draws on {R.cid.nunique()} slates (PA room 10th score median {R.groupby('cid').p10.first().median():.1f}, 1st {R.groupby('cid').p1.first().median():.1f})")
for yr in ("2024", "2025", "all"):
    r = R if yr == "all" else R[R.yr == yr]
    print(f"{yr}: share with a lineup >= 10th: pool {np.mean(r.pool10 > 0):.3f}, kept50 {np.mean(r.k50_10 > 0):.3f}, entered20 {np.mean(r.e20_10 > 0):.3f}; >= 1st: pool {np.mean(r.pool1 > 0):.3f}"
          f" | top-100: entered20 {np.mean(r.e20_100 > 0):.3f} | pool best - 10th: median {np.median(r.pool_best - r.p10):+.1f}; e20 best - 10th {np.median(r.e20_best - r.p10):+.1f}"
          f" | best pool lineup k3 rank median {np.median(r.best_rank):.0f} (in kept50 {r.best_in_k50.mean():.3f}) | max single payout median ${r.maxpay.median():.0f}, max ${r.maxpay.max():.0f}")
# by slate: does any seed/draw ever reach top 10?
s = R.groupby("cid").agg(pool10=("pool10", lambda x: (x > 0).mean()), e20=("e20_10", lambda x: (x > 0).mean()), gap=("pool_best", "max"), p10=("p10", "first"))
s["gap"] = s.gap - s.p10; print("\nslates where some pool reaches the 10th:", int((s.pool10 > 0).sum()), "of", len(s)); print(s.sort_values("gap", ascending=False).head(8).round(2).to_string())
