"""Q364 (researcher, from track 3 T3-128): beneficiaries of a star's absence (Q233 'promoted': team's RB1/TE1/WR1 Out/Doubtful, next man
by prior-3-week usage) on the 2024-25 Milly labs. Part 1: projection error (act - SS proj) and ownership (real Milly %drafted vs SS
pre-lock own) for promoted vs others at similar projection. Part 2: exposure cap 20% on promoted players in the kept 50 vs none;
n20 (#1-20 and the live t3x4+8 entries) and n50 metrics (gap / top5 / top-1% hits) vs Q309 MDEs, seeds 7-19."""
import os, sys, glob, pickle, numpy as np, pandas as pd
sys.path.insert(0, "/home/user/q182"); sys.path.insert(0, "../sabersim")
import injtags, ssload
from q279 import selc
IDX = {r["contest_id"]: r for r in ssload.index()}
def job(f):
    lab = pickle.load(open(f, "rb")); cid = str(lab["cid"]); P = lab["P"]; keys = list(P); pos_ = {k: j for j, k in enumerate(keys)}
    y, w = injtags.wk(lab["date"]); z = ssload.field(IDX[cid]); pl = z["pl"]
    act = lambda i: (P[i].get("act_fix") if P[i].get("act_fix") is not None else P[i]["act"]) or 0
    prom = {i for i in P if P[i]["pos"] in ("RB", "WR", "TE") and injtags.promoted(y, w, P[i]["team"], P[i]["pos"], P[i]["name"]) == "promoted"}
    pr = [dict(date=str(lab["date"]), prom=i in prom, pos=P[i]["pos"], proj=P[i]["proj"], err=act(i) - P[i]["proj"], own=P[i]["own"], real=pl[i].get("drafted", np.nan)) for i in P if P[i]["pos"] in ("RB", "WR", "TE")]
    X = np.stack([np.asarray(lab["X"][k]["ss"], np.float32) for k in keys]); out = []
    for s in (7, 11, 13, 17, 19):
        g = f"/home/user/t375p/pools/genlab_{cid}_{s}_400_avg.pkl"
        if not os.path.exists(g): continue
        L = [tuple(c) for c in pickle.load(open(g, "rb"))["cands"]]; Lj = np.array([[pos_[i] for i in c] for c in L]); A = np.array([sum(act(i) for i in c) for c in L])
        T = sum(X[Lj[:, c]] for c in range(9)).T; k3 = T.mean(0) + 3 * T.std(0)
        for arm, pc in (("none", None), ("cap20", {i: .2 for i in prom} if prom else None)):
            k50 = selc(L, k3, 50, pcap=pc)
            for n, ks in (("n20", k50[:20]), ("t3x4+8", [k50[j] for j in [0, 1, 2] * 4 + list(range(3, 11))]), ("n50", k50)):
                a = np.sort(A[ks])[::-1]
                out.append(dict(date=str(lab["date"]), seed=s, arm=arm, n=n, nprom=len(prom), expo=np.mean([any(i in prom for i in L[j]) for j in ks]),
                                gap=lab["first"] - a[0], top5=a[:5].mean(), h1=int((A[ks] >= lab["top1"]).sum())))
    return pr, out
if __name__ == "__main__":
    from multiprocessing import Pool
    PR, OUT = [], []
    with Pool(4) as p:
        for a, b in p.imap_unordered(job, sorted(glob.glob("/home/user/t375b/labs/lab_*.pkl"))): PR += a; OUT += b
    pr = pd.DataFrame(PR); o = pd.DataFrame(OUT); pd.to_pickle((pr, o), "/home/user/q182/q364.pkl")
    pr = pr[pr.proj >= 5]; pr["pb"] = pd.cut(pr.proj, [5, 8, 11, 15, 40])
    print("players proj>=5:", len(pr), "promoted:", int(pr.prom.sum()))
    t = pr.groupby(["pb", "prom"], observed=True).agg(n=("err", "size"), err=("err", "mean"), own=("own", "mean"), real=("real", "mean")).round(2); print(t)
    pm = pr[pr.prom]; ot = pr[~pr.prom]
    print(f"promoted mean err {pm.err.mean():+.2f} (se {pm.err.std()/np.sqrt(len(pm)):.2f}) vs others {ot.err.mean():+.2f}; real/pre-lock own ratio promoted {pm.real.mean()/pm.own.mean():.2f} vs others {ot.real.mean()/ot.own.mean():.2f}")
    for n, g in o.groupby("n"):
        m = g.groupby("arm")[["expo", "gap", "top5", "h1"]].mean()
        d = (g[g.arm == "cap20"].set_index(["date", "seed"])[["gap", "top5", "h1"]] - g[g.arm == "none"].set_index(["date", "seed"])[["gap", "top5", "h1"]])
        print(f"{n}: none expo {m.loc['none','expo']:.2f} cap20 expo {m.loc['cap20','expo']:.2f} | cap20 - none: gap {d.gap.mean():+.2f} top5 {d.top5.mean():+.2f} h1 {d.h1.mean():+.3f} (slates with promoted {g[g.nprom>0].date.nunique()})")
