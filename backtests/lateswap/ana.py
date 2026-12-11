import pandas as pd, numpy as np, sys
a1=pd.read_pickle("lsx.pkl"); a2=pd.read_pickle("lsx26.pkl"); a1["seed"]=a1.seed.astype(str); df=pd.concat([a1,a2],ignore_index=True)
mets=["m_gap10","m_t1","m_t01","m_top10","m_mp","p_gap10","p_t1","p_t01","p_top10","p_prize","p_mp","pa10_oos","pt01_oos"]
idx=["yr","cid","seed","opt"]; base=df[df.plan=="none"].set_index(idx); rng=np.random.default_rng(0); res=[]
for yr in ("2024","2025","2026","all"):
  for pn in ["cond_all","alive","bust","split","meanfix"]:
    a=df[df.plan==pn].set_index(idx)
    if yr!="all": a=a[a.index.get_level_values("yr")==yr]
    dd=(a[mets]-base.loc[a.index,mets]); g=dd.groupby(level=["yr","cid"]).mean()
    r=dict(yr=yr,plan=pn,nswap=round(a.nswap.mean(),1))
    for m in mets:
      v=g[m].dropna().values; bs=np.array([rng.choice(v,len(v)).mean() for _ in range(2000)])
      r[m]=f"{v.mean():+.3g}" + ("*" if (np.percentile(bs,5)>0 or np.percentile(bs,95)<0) else "")
    res.append(r)
out=pd.DataFrame(res); print(out.to_string(index=False))
print(base.groupby("yr")[mets].mean().round(4).T)
# raw counts of top-0.1% / top-1% entries by plan
print(df.groupby(["yr","plan"])[["m_t01","p_t01","m_t1","p_t1","m_top10","p_top10"]].sum())
