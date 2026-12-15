import pandas as pd, numpy as np, sys
d=pd.read_pickle(sys.argv[1]); print(d.groupby("set").rho.mean().round(3).to_dict(), d.groupby(["yr","set"]).poolbest.mean().unstack().round(1).to_dict())
M=["top10","c01","prize","g10"]
for arm in ("t3x4+8","q4","g1.0"):
  g0=d[d.arm==arm]
  for yr,g in list(g0.groupby("yr"))+[("pooled",g0)]:
    s=g.groupby(["cid","set"])[M].mean().unstack("set"); out=[]
    for m in M:
      t=f"{m} ctl {s[(m,'ctl')].mean():.2f}"
      for c in [c for c in ("rn0.67","rnusage","rnutd","rnuypo","rnuscr") if (m,c) in s]:
        x=(s[(m,c)]-s[(m,"ctl")]).dropna(); se=x.std()/np.sqrt(len(x)); t+=f" {c}(n{len(x)}) {x.mean():+.2f}[{x.mean()-1.645*se:+.2f},{x.mean()+1.645*se:+.2f}]"
      out.append(t)
    print(arm,yr,"\n  "+"\n  ".join(out))
