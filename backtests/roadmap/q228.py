"""Q228 (roadmap, GT): the Q219 test for classic. Real Milly fields on the t375 Sundays (2024-25): each field lineup's SaberSim projected
points; top-1% / top-0.1% finish rate by projection bucket within its board (top 1% / 1-5% / 5-20% / 20-50% / bottom 50%)."""
import os, sys, glob, pickle, numpy as np, pandas as pd
B = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, B); sys.path.insert(0, os.path.join(B, "sabersim"))
import paths  # noqa
import ssload
rows = {r["contest_id"]: r for r in ssload.index()}; R = []
for f in sorted(glob.glob("/home/user/t375b/labs/lab_*.pkl")):
    lab = pickle.load(open(f, "rb")); cid = str(lab["cid"]); z = ssload.field(rows[cid]); pl = z["pl"]
    pj = np.array([p["proj"] if p["proj"] == p["proj"] else 0 for p in pl]); P = z["P"]; N = len(P); pts = z["pts"]
    LP = pj[P].sum(1); pct = (-LP).argsort().argsort() / N; above = np.searchsorted(-pts, -pts, side="left")
    b = pd.cut(pct, [-1e-9, .01, .05, .2, .5, 1.0], labels=["top1%", "1-5%", "5-20%", "20-50%", "bot50%"])
    df = pd.DataFrame(dict(b=b, t1=above < .01 * N, t01=above < .001 * N))
    for k, g in df.groupby("b", observed=True): R.append(dict(yr=lab["date"][:4], b=k, n=len(g), t1=g.t1.mean(), t01=g.t01.mean()))
    print(lab["date"], N, flush=True)
d = pd.DataFrame(R)
print(d.groupby(["b", "yr"], observed=True).apply(lambda g: pd.Series(dict(t1x=np.average(g.t1, weights=g.n) / .01, t01x=np.average(g.t01, weights=g.n) / .001))).unstack("yr").round(2).to_string())
