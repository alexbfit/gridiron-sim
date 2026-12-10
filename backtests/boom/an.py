import pandas as pd, numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score, log_loss
d = pd.read_pickle("/root/boomlab/feat.pkl")
r = pd.read_json('backtests/boom/raw/results.jsonl.gz', lines=True)
r = r[r.method=="sim"][["slate_id","site_player_id","actual","own_actual"]].rename(columns={"actual":"ract"})
d = d.merge(r, on=["slate_id","site_player_id"], how="left")
d["act"] = d.ract.fillna(d.actual)
d = d[d.position.isin(["WR","RB","TE"])].copy()
d["boom"] = (d.act >= np.maximum(15, 2*d.sim_l)).astype(int)
d["mid"] = d.salary.between(4000, 7000)
print("WR/RB/TE rows", len(d), "booms", d.boom.sum(), "mid-salary booms", d[d.mid].boom.sum())
print(d[d.boom==1].groupby(pd.cut(d.sim_l,[-1,2,4,6,8,10,13,40])).size().rename("booms by lock proj"))
print(d[d.boom==1].groupby(pd.cut(d.snap3,[-.01,.2,.35,.5,.65,1.01])).size().rename("booms by prior snap%"), "nan snap3:", d[d.boom==1].snap3.isna().sum())
d.to_pickle("/root/boomlab/d.pkl")
