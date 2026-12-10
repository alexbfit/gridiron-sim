import re,pandas as pd,numpy as np,sys
rows=[]
for f in sys.argv[1:]:
    for l in open(f):
        m=re.match(r"(\d+) (\S+) .*'sep': np.float64\(([\d.]+)\), 'auc': np.float64\(([\d.]+)\)",l)
        if m: rows.append(dict(W=int(m[1]),arm=m[2],sep=float(m[3]),auc=float(m[4])))
D=pd.DataFrame(rows).drop_duplicates(["W","arm"])
def fam(a):
    for s in ("L10b","L10c","L10"):
        if a.startswith(s): return "L10"+a[len(s):] or "L10"
    return a
D["fam"]=D.arm.map(fam)
G=D.groupby(["W","fam"])[["sep","auc"]].mean().reset_index()
P=G.pivot(index="W",columns="fam",values="sep"); A=G.pivot(index="W",columns="fam",values="auc")
print(P.round(2).to_string())
for c in P.columns:
    d=(P[c]-P["L10"]).dropna(); da=(A[c]-A["L10"]).dropna()
    print(f"{c:10s} sep mean {P[c].mean():.3f} med {P[c].median():.3f} | auc {A[c].mean():.3f} | vs L10 sep {d.mean():+.3f} (t {d.mean()/max(d.std(ddof=1),1e-9)*np.sqrt(len(d)):.1f}) auc {da.mean():+.3f} (t {da.mean()/max(da.std(ddof=1),1e-9)*np.sqrt(len(da)):.1f}) n{len(d)}")
