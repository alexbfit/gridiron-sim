"""Q476: Sun-Mon stacking-rule arms (genlab_s: mnf / bb0 / qb1) vs live pools (genlab_k avg), seeds 13/17/19, t3x4+8 (k3 + 35%).
Means: props = each lab's own ss draws rescaled per player to mean(pp)/mean(ss) on roadmap's q400-patched labs (27, 2024-25);
SS = own ss draws on all 37. Draw sets ss / ss2 / ss3 (Q443). Metrics per year: field pct of the 20, top-1% entries per slate.
Control: live seed s vs live seed s' (seed swap)."""
import os, sys, glob, pickle, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import tot, act, select  # noqa
LD, QD, DD, GD = "/home/user/labsm", "/home/user/labsm_q400", "/home/user/draws/labx", "/home/user/labsm/gen/lab"
SEEDS = (13, 17, 19); ARMS = ("live", "mnf", "bb0", "qb1")
def pctf(kn):
    xs = [kn[0] - 60, kn[0], kn[1], kn[2], kn[3], kn[4]]; ys = [0, 50, 90, 99, 99.9, 100]; return lambda a: np.interp(a, xs, ys)
res = {}
for fl in sorted(glob.glob(f"{LD}/lab_*.pkl")):
    l = pickle.load(open(fl, "rb")); cid = int(l["cid"]); yr = str(l["date"])[:4]; pts = np.asarray(l["pts"])
    f = pctf([np.quantile(pts, .5), np.quantile(pts, .9), l["top1"], l["top01"], l["first"]])
    ids = list(l["P"]); z = np.load(f"{DD}/draws_{cid}.npz"); col = {i: k for k, i in enumerate(z["ids"])}
    D = {"ss": {i: np.asarray(l["X"][i]["ss"], float) for i in ids}}
    for t in ("ss2", "ss3"): D[t] = {i: z[t][:, col[i]].astype(float) for i in ids}
    q = f"{QD}/lab_{cid}.pkl"; tgt = {}
    if os.path.exists(q):
        lq = pickle.load(open(q, "rb")); tgt = {i: float(np.mean(lq["X"][i]["pp"])) for i in ids if i in lq["X"] and "pp" in lq["X"][i]}
    Pl = {i: dict(l["P"][i], act=l["P"][i].get("act_fix", l["P"][i]["act"])) for i in ids}
    for s in SEEDS:
        for a in ARMS:
            g = f"{GD}/genlab_{cid}_{s}_400_avg.pkl" if a == "live" else f"{GD}/genlab_{cid}_{s}_400_avg_{a}.pkl"
            if not os.path.exists(g): continue
            L = [tuple(c) for c in pickle.load(open(g, "rb"))["cands"] if all(i in Pl for i in c)]; A = act(L, Pl)
            for mm in (("ss", "props") if tgt else ("ss",)):
                for t, MM in D.items():
                    M2 = MM if mm == "ss" else {i: MM[i] * (tgt.get(i, MM[i].mean()) / max(MM[i].mean(), .1)) for i in ids}
                    T = tot(L, M2); k3 = T.mean(0) + 3 * T.std(0); kept = select(L, k3, 50); ka = A[kept]
                    x = np.r_[np.repeat(ka[:3], 4), ka[3:11]]
                    res[(cid, yr, s, a, mm, t)] = (float(f(x).mean()), int((x >= l["top1"]).sum()))
    print(cid, flush=True)
pickle.dump(res, open("/home/user/q476.pkl", "wb"))
for mm in ("props", "ss"):
    for yr in ("2024", "2025", "2026", "all"):
        ks = [k for k in res if k[4] == mm and k[3] == "live" and (yr == "all" or k[1] == yr)]
        if not ks: continue
        line = [f"{mm} {yr} (n {len(ks)}): live pct {np.mean([res[k][0] for k in ks]):.2f} top1%/slate {np.mean([res[k][1] for k in ks]):.2f}"]
        for a in ARMS[1:]:
            pr = [(res[k[:3] + (a,) + k[4:]], res[k]) for k in ks if k[:3] + (a,) + k[4:] in res]
            if not pr: continue
            d = np.array([x[0] - y[0] for x, y in pr]); h = np.array([x[1] - y[1] for x, y in pr])
            line.append(f"{a}: pct {d.mean():+.2f} (se {d.std(ddof=1)/np.sqrt(len(d)):.2f}) top1% {h.mean():+.2f} n {len(pr)}")
        c = [(res[k], res[k[:2] + (SEEDS[(SEEDS.index(k[2]) + 1) % 3],) + k[3:]]) for k in ks if k[:2] + (SEEDS[(SEEDS.index(k[2]) + 1) % 3],) + k[3:] in res]
        if c: d = np.array([x[0] - y[0] for x, y in c]); line.append(f"seed-swap control: pct sd of diff {d.std(ddof=1):.2f}, mean |diff| {np.abs(d).mean():.2f}")
        print(" | ".join(line))
