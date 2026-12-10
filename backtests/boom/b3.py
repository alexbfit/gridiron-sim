import pandas as pd, numpy as np
c = pd.read_pickle("/root/boomlab/c.pkl")
p = c[c.p_l_reception_yds.notna() & c.p_e_reception_yds.notna()].copy()
b = pd.qcut(p.sim_l, 5, labels=False, duplicates="drop"); p["ex"] = p.boom - p.groupby(b).boom.transform("mean")
p["mv"] = pd.cut(p.d_recy, [-99,-5,-1.5,1.5,5,99], labels=["down5+","down","flat","up","up5+"])
print("propped receivers", len(p), "booms", p.boom.sum())
for lab, s in [("all wks", p), ("wk4-9", p[p.week<=9]), ("wk10-13", p[p.week>=10]), ("$4-7K", p[p.mid])]:
    print(lab, s.groupby("mv").agg(n=("boom","size"), boom=("boom","mean"), adj=("ex","mean")).round(3).T.to_string(), sep="\n")
rng=np.random.default_rng(2); up = p.d_recy>=1.5
wk = p.assign(up=up).groupby(["week","up"]).ex.agg(["sum","count"]).unstack()
S1,N1,S0,N0 = [wk[(a,bb)].values for a,bb in [("sum",True),("count",True),("sum",False),("count",False)]]
bo=[(lambda i:S1[i].sum()/N1[i].sum()-S0[i].sum()/N0[i].sum())(rng.integers(0,10,10)) for _ in range(4000)]
print("up>=1.5 vs rest (proj-adj):", round(S1.sum()/N1.sum()-S0.sum()/N0.sum(),3), np.percentile(bo,[2.5,97.5]).round(3))
