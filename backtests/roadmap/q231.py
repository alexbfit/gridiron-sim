"""Q231: mechanism of Q222. Real 2024 Showdown boards: by field projection bucket, mean copies of the lineup in the field, mean
real points percentile, and prize per entry with/without the split (prize if it were the only copy)."""
import pickle, collections, numpy as np, pandas as pd
Z = pickle.load(open("../cache/sabersim/sd2024.pkl", "rb")); R = []
for z in Z:
    pj = np.array([float(r["proj"]) if r["proj"] else 0.0 for r in z["ss"]]); nm = [(r["name"], r["team"]) for r in z["ss"]]
    lu = z["lu"]; N = len(lu); key = [(nm[r[0]],) + tuple(sorted(nm[i] for i in r[1:])) for r in lu]; cnt = collections.Counter(key)
    LP = 1.5 * pj[lu[:, 0]] + pj[lu[:, 1:]].sum(1); pct = (-LP).argsort().argsort() / N
    pts = z["pts"]; above = np.searchsorted(-pts, -pts, side="left"); tie = np.searchsorted(-pts, -pts, side="right") - above
    pay = z["pay"]; cp = np.concatenate([[0], np.cumsum(pay), np.zeros(1)]); unit = pay.sum() / N
    split = (cp[above + tie] - cp[above]) / tie / unit; solo = pay[np.minimum(above, N - 1)] / unit
    R.append(pd.DataFrame(dict(b=pd.cut(pct, [-1e-9, .01, .05, .2, .5, 1], labels=["top1%", "1-5%", "5-20%", "20-50%", "bot50%"]), copies=[cnt[k] for k in key],
                               ptspct=1 - above / N, split=split, solo=solo)))
d = pd.concat(R)
print(d.groupby("b", observed=True).agg(copies=("copies", "mean"), med_copies=("copies", "median"), pts_pct=("ptspct", "mean"), prize_split=("split", "mean"), prize_if_solo=("solo", "mean")).round(3).to_string())
