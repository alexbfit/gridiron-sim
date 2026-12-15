"""Q314a: does the field's ownership-vs-projection gap predict (act - SS proj)? gap = resid of log(own+.5) on z(value), z(proj) within date x pos."""
import glob, pickle, numpy as np, pandas as pd
rows = []
for f in sorted(glob.glob("/home/user/t375b/labs/lab_*.pkl")):
    l = pickle.load(open(f, "rb"))
    for i, p in l["P"].items():
        a = p.get("act_fix") if p.get("act_fix") is not None else p["act"]
        rows.append(dict(date=str(l["date"]), i=i, pos=p["pos"], proj=p["proj"], sal=p["salary"], own=p["own"] or 0, act=a or 0))
D = pd.DataFrame(rows).fillna({"own": 0, "act": 0}); D = D[D.proj > 0.5]; D["yr"] = D.date.str[:4]
D["lo"] = np.log(D.own + .5); D["val"] = D.proj / D.sal * 1000
z = lambda s: (s - s.mean()) / (s.std() or 1)
for c in ("val", "proj"): D["z" + c] = D.groupby(["date", "pos"])[c].transform(z)
def res(g):
    X = np.c_[np.ones(len(g)), g.zval, g.zproj, g.zproj ** 2]; b = np.linalg.lstsq(X, g.lo, rcond=None)[0]; return pd.Series(g.lo - X @ b, index=g.index)
D["gap"] = D.groupby(["date", "pos"], group_keys=False).apply(res); D["r"] = D.act - D.proj; D = D[np.isfinite(D.gap)]
for y, g in D.groupby("yr"):
    for pos, h in list(g.groupby("pos")) + [("all", g)]:
        b = np.polyfit(h.gap, h.r, 1)[0]; c = np.corrcoef(h.gap, h.r)[0, 1]
        print(y, pos, len(h), f"slope {b:+.2f} pts per log-own unit, corr {c:+.3f}, gap sd {h.gap.std():.2f}")
D.to_pickle("/home/user/q182/q314a.pkl")
