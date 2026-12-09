"""Q456 (cheap version): does a bigger candidate pool help t3x4+8? T3-75 main labs, props means, draw sets d1/ss2/ss3 (Q443).
Arms: single 400 pool (seed s), union of 3 seeds (~1,200), union of 5 seeds (~2,000; seeds 7/11/13/17/19). One longer generator run
(g1000) was already no better than 400 in RM3. Metrics: mean field pct of the 20, top-1% of #1, of #2-3, of #4-11 (counts per lineup slot)."""
import os, sys, glob, pickle, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import tot, act, select  # noqa
LD, DD, GD = "/home/user/t375labs", "/home/user/draws/t375", "/home/user/gridiron-sim/backtests/track3/gen/lab"
S5 = (7, 11, 13, 17, 19)
def pctf(kn):
    xs = [kn[0] - 60, kn[0], kn[1], kn[2], kn[3], kn[4]]; ys = [0, 50, 90, 99, 99.9, 100]; return lambda a: np.interp(a, xs, ys)
res = {}
for fl in sorted(glob.glob(f"{LD}/lab_*.pkl")):
    l = pickle.load(open(fl, "rb")); cid = int(l["cid"]); pts = np.asarray(l["pts"])
    f = pctf([np.quantile(pts, .5), np.quantile(pts, .9), l["top1"], l["top01"], l["first"]])
    ids = list(l["P"]); z = np.load(f"{DD}/draws_{cid}.npz"); col = {i: k for k, i in enumerate(z["ids"])}
    pm = {i: float(np.mean(l["X"][i]["props"])) for i in ids}
    Ms = {"d1": {i: np.asarray(l["X"][i]["props"], float) for i in ids}}
    for t in ("ss2", "ss3"): Ms[t] = {i: z[t][:, col[i]] * (pm[i] / max(float(z[t][:, col[i]].mean()), .1)) for i in ids}
    Pl = {i: dict(l["P"][i], act=l["P"][i].get("act_fix", l["P"][i]["act"])) for i in ids}
    pools = {}
    for s in S5:
        g = f"{GD}/genlab_{cid}_{s}_400_avg.pkl"
        if os.path.exists(g): pools[s] = [tuple(sorted(c)) for c in pickle.load(open(g, "rb"))["cands"] if all(i in Pl for i in c)]
    if len(pools) < 5: continue
    arms = {f"s{s}": pools[s] for s in S5}
    for k, trio in enumerate(((7, 11, 13), (11, 13, 17), (13, 17, 19), (17, 19, 7), (19, 7, 11))): arms[f"u3_{k}"] = list(dict.fromkeys(sum((pools[s] for s in trio), [])))
    arms["u5"] = list(dict.fromkeys(sum((pools[s] for s in S5), [])))
    for a, L in arms.items():
        A = act(L, Pl)
        for t, MM in Ms.items():
            T = tot(L, MM); k3 = T.mean(0) + 3 * T.std(0); kept = select(L, k3, 50); ka = A[kept]
            x = np.r_[np.repeat(ka[:3], 4), ka[3:11]]
            res[(cid, a, t)] = (float(f(x).mean()), int(ka[0] >= l["top1"]), int((ka[1:3] >= l["top1"]).sum()), int((ka[3:11] >= l["top1"]).sum()), len(L))
    print(cid, flush=True)
pickle.dump(res, open("/home/user/q456.pkl", "wb"))
cids = sorted({k[0] for k in res})
def agg(prefix):
    v = np.array([res[k] for k in res if k[1].startswith(prefix)]); return v.mean(0), len(v)
for p in ("s", "u3_", "u5"):
    m, n = agg(p); print(f"{p:4s} (n {n}): pool {m[4]:.0f}  pct {m[0]:.2f}  #1 top-1% {m[1]:.3f}  #2-3 {m[2]:.3f}  #4-11 {m[3]:.3f}")
# paired by lab x draw set: u5 - mean(single), u3 mean - mean(single); control: one single seed vs another
d5, d3, dc = [], [], []
for c in cids:
    for t in ("d1", "ss2", "ss3"):
        s = np.array([res[(c, f"s{x}", t)][0] for x in S5]); u3 = np.mean([res[(c, f"u3_{k}", t)][0] for k in range(5)])
        d5.append(res[(c, "u5", t)][0] - s.mean()); d3.append(u3 - s.mean()); dc.append(s[0] - s[1:].mean())
for nm, d in (("u5 - single", d5), ("u3 - single", d3), ("control s7 - other singles", dc)):
    d = np.array(d); print(f"{nm}: pct {d.mean():+.2f} (se {d.std(ddof=1)/np.sqrt(len(d)):.2f})")
