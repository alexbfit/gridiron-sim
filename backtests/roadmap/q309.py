"""Q309 + Q308 (researcher): placebo noise floor for the Milly-field metrics every track uses, by n (20 = kept50[0:40:2], 50, 150).
Seed 7 pools (genlab avg, 400 cands), ss means, 60 reps of draws x (1 + N(0, .02)) per player (|corr change| ~.0015). Metrics per slate:
gap = 1st-place score - our best actual; top5 = mean of our 5 best actuals; h1 / h01 = our lineups at or above the Milly top-1% / top-0.1% line.
Reports the placebo sd per slate and of the 32-slate mean (what a paired test compares), and Q308's minimum detectable effect (80% power,
two-sided .05, paired arms with this noise: 2.8 x sd of the mean diff, diff sd = sqrt(2) x sd if independent placebo)."""
import os, glob, pickle, numpy as np, pandas as pd
from multiprocessing import Pool
from q279 import selc
R = 60
def job(f):
    lab = pickle.load(open(f, "rb")); cid = str(lab["cid"]); P = lab["P"]; keys = list(P); pos_ = {k: j for j, k in enumerate(keys)}; out = []
    g = f"/home/user/t375p/pools/genlab_{cid}_7_400_avg.pkl"
    if not os.path.exists(g): return out
    X = np.stack([np.asarray(lab["X"][k]["ss"], np.float32) for k in keys])
    act = lambda i: (P[i].get("act_fix") if P[i].get("act_fix") is not None else P[i]["act"]) or 0
    L = [tuple(c) for c in pickle.load(open(g, "rb"))["cands"]]; Lj = np.array([[pos_[i] for i in c] for c in L]); A = np.array([sum(act(i) for i in c) for c in L])
    rng = np.random.default_rng(int(cid) % 2**31)
    for r in range(-1, R):
        e = np.ones(len(keys), np.float32) if r < 0 else (1 + rng.normal(0, .02, len(keys))).astype(np.float32)
        T = (X * e[:, None])[Lj].sum(1); k3 = T.mean(1) + 3 * T.std(1); kept150 = selc(L, k3, 150)
        for n, ks in ((20, selc(L, k3, 50)[0:40:2]), (50, selc(L, k3, 50)), (150, kept150)):
            a = np.sort(A[ks])[::-1]
            out.append(dict(date=str(lab["date"]), rep=r, n=n, gap=lab["first"] - a[0], top5=a[:5].mean(), h1=int((a >= lab["top1"]).sum()), h01=int((a >= lab["top01"]).sum())))
    return out
if __name__ == "__main__":
    rows = []
    with Pool(4) as p:
        for r in p.imap_unordered(job, sorted(glob.glob("/home/user/t375b/labs/lab_*.pkl"))): rows += r
    df = pd.DataFrame(rows); df.to_pickle("/home/user/q182/q309.pkl"); pl = df[df.rep >= 0]; ns = df.date.nunique()
    print(f"slates {ns}, reps {R}")
    for n, g in pl.groupby("n"):
        out = []
        for m in ("gap", "top5", "h1", "h01"):
            sd_slate = g.groupby("date")[m].std().mean(); sd_mean = g.groupby("rep")[m].mean().std(); base = df[(df.rep < 0) & (df.n == n)][m].mean()
            out.append(f"{m}: base {base:.2f} sd/slate {sd_slate:.2f} sd of {ns}-slate mean {sd_mean:.3f} MDE {2.8*np.sqrt(2)*sd_mean:.3f}")
        print(f"n {n:3} | " + " | ".join(out))
