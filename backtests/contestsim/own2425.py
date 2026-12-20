import sys, numpy as np, pandas as pd, lightgbm as lgb
sys.path.insert(0,'/home/user/gridiron-sim/jobs'); import own_model as om
P=dict(objective='cross_entropy',learning_rate=0.03,num_leaves=15,min_data_in_leaf=40,feature_fraction=0.8,bagging_fraction=0.8,bagging_freq=1,lambda_l2=2.0,verbose=-1,seed=1)
A=pd.read_pickle('all.pkl'); M=A[A.actual_own_milly.notna()&~A.sd].copy(); M['season']=np.where(M.date.dt.month>=8,M.date.dt.year,M.date.dt.year-1)
print(M.columns.tolist()); parts=[]
for s,d in M[M.season<=2025].groupby('slate'):
    d=d.drop_duplicates('key'); d=d[(d.proj>0)&d.pos.isin(om.POS)&(d.salary>0)]
    X=pd.DataFrame(om.features(d.pos.values,d.salary.values,d.team.values,d.opp.values,d.proj.values),columns=om.FEATS); X['y']=d.actual_own_milly.values; parts.append(X)
T0=pd.concat(parts,ignore_index=True); print(len(T0), len(parts))
m=lgb.train(P,lgb.Dataset(T0[om.FEATS],(T0.y/100).clip(0,1)),600); m.save_model('/home/user/csfix/own/cl_own_2425.txt'); print("saved")
