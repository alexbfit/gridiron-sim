"""Q512: is PR 21's p999 edge draw noise? Real 2024-25 PA main boards (t375 labs, biggest $3 20-max room), genlab seeds 7/11, props means.
Rank keys from 2k draws (d0 = lab ss; d1 = re-draw control from ss2) and from 6k (d0+d1+d2 concatenated, the most the labs hold):
k3, p999, CVaR99.5 (mean of top 0.5% of draws), CVaR99. selc 35% cap, top 20 -> t3x4+8. Realized: top-0.1% hits among the 11
distinct lineups, best gap to the real 10th, prize, mean field pct. Overlap of top-11 sets vs p999_2k(d0)."""
import os, glob, pickle, numpy as np, pandas as pd, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "lateswap"))
from multiprocessing import Pool
import q427
from q427 import prep, selc, prize, T38
def cvar(T, q):
    k = max(1, int(round(T.shape[1] * q))); return np.sort(T, axis=1)[:, -k:].mean(1)
def job(args):
    f, seed = args; s = prep(f)
    if s is None: return []
    g = f"{q427.T375}/pools/genlab_{s['cid']}_{seed}_400_avg.pkl"
    if not os.path.exists(g): return []
    pos_ = {k: j for j, k in enumerate(s["keys"])}; L = [tuple(c) for c in pickle.load(open(g, "rb"))["cands"]]; Lj = np.array([[pos_[i] for i in c] for c in L])
    A = s["act"][Lj].sum(1); pts, pay = s["pts"], s["pay"]; n = len(pts); t01 = pts[max(0, int(.001 * n) - 1)]; tenth = pts[9]
    Ts = [s["D"][i][Lj].sum(1) for i in range(3)]; T6 = np.concatenate(Ts, 1)
    SC = {}
    for nm, T in (("2k", Ts[0]), ("2k_d1", Ts[1]), ("2k_d2", Ts[2]), ("6k", T6)):
        m, sd = T.mean(1), T.std(1)
        SC[f"k3_{nm}"] = m + 3 * sd; SC[f"p999_{nm}"] = np.quantile(T, .999, axis=1); SC[f"cv995_{nm}"] = cvar(T, .005); SC[f"cv99_{nm}"] = cvar(T, .01)
    rows = []; top = {}
    for arm, sc in SC.items():
        k50 = selc(L, sc, 50)
        if len(k50) < 20: continue
        top[arm] = set(k50[:11]); ix = np.array(k50[:20])[T38]; a = A[ix]; rk = np.searchsorted(-pts, -a - .005, side="right")
        rows.append(dict(yr=s["yr"], cid=s["cid"], seed=seed, n=n, arm=arm, t01=int((A[np.array(k50[:11])] >= t01).sum()), gap10=float(a.max() - tenth),
                         prize=float(prize(a, pts, pay).sum()), mp=float(1 - rk.mean() / n)))
    for r in rows:
        r["ov_p999_2k"] = len(top[r["arm"]] & top["p999_2k"]) if "p999_2k" in top else np.nan
    print(s["cid"], seed, flush=True); return rows
if __name__ == "__main__":
    jobs = [(f, sd) for f in sorted(glob.glob("/home/user/t375b/labs/lab_*.pkl")) for sd in (7, 11)]; rows = []
    with Pool(4) as p:
        for r in p.imap_unordered(job, jobs): rows += r
    df = pd.DataFrame(rows); df.to_pickle("/home/user/q512.pkl")
    pd.set_option("display.width", 250)
    print(df.groupby("arm")[["t01", "gap10", "prize", "mp", "ov_p999_2k"]].mean().round(3))
    print(df.groupby(["yr", "arm"])[["t01", "gap10", "prize", "mp"]].mean().round(3))
