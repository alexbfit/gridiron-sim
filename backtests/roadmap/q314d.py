"""Q314d: per Sunday, our live20 (seed 7) minus real-Milly-field mean, in SS projection vs in actual points. If the field knows more than SS proj, the actual gap < proj gap."""
import os, sys, glob, pickle, numpy as np, pandas as pd
sys.path.insert(0, "../sabersim"); import ssload
from q279 import selc
rows = []
IX = {r["contest_id"]: r for r in ssload.index()}
for f in sorted(glob.glob("/home/user/t375b/labs/lab_*.pkl")):
    lab = pickle.load(open(f, "rb")); cid = str(lab["cid"]); P = lab["P"]; keys = list(P); pos_ = {k: j for j, k in enumerate(keys)}
    z = ssload.field(IX[cid]); npl = len(z["pl"]); proj = np.zeros(npl); act = np.zeros(npl)
    for i, p in P.items(): proj[i] = p["proj"]; act[i] = (p.get("act_fix") if p.get("act_fix") is not None else p["act"]) or 0
    X = np.stack([np.asarray(lab["X"][k]["ss"], np.float32) for k in keys])
    for s in (7, 11, 13):
        g = f"/home/user/t375p/pools/genlab_{cid}_{s}_400_avg.pkl"
        if not os.path.exists(g): continue
        L = [tuple(c) for c in pickle.load(open(g, "rb"))["cands"]]; Lj = np.array([[pos_[i] for i in c] for c in L])
        T = sum(X[Lj[:, c]] for c in range(9)).T; k3 = T.mean(0) + 3 * T.std(0); live = selc(L, k3, 50)[0:40:2]
        Lv = np.array([list(L[j]) for j in live]); F = z["P"]
        fa = act[F].sum(1); fp = proj[F].sum(1); top = fa >= np.quantile(fa, .99)
        rows.append(dict(yr=str(lab["date"])[:4], date=lab["date"], seed=s, gp=proj[Lv].sum(1).mean() - fp.mean(), ga=act[Lv].sum(1).mean() - fa.mean(),
                         gp_top=fp[top].mean() - fp.mean(), ga_sd=act[Lv].sum(1).std(), f_sd=fa.std(), fp_sd=fp.std()))
df = pd.DataFrame(rows); print(df.groupby("yr")[["gp", "ga", "gp_top", "ga_sd", "f_sd", "fp_sd"]].mean().round(2)); print(df.groupby("yr")[["gp","ga"]].sem().round(2))
