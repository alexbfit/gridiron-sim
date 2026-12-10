import pandas as pd, numpy as np, warnings; warnings.filterwarnings("ignore")
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score, log_loss
d = pd.read_pickle("/root/boomlab/d.pkl")
d = d.drop_duplicates(["week","player_id"], keep="last")
d["out_l"] = d.b_l_st.isin(["O","IR","D","PUP","SUS","OUT"]) | (d.sim_l <= 0.05)
c = d[(d.p_l.notna() | (d.sim_l>=4)) & ~d.out_l].copy()
eps = 1.0
c["lsim"] = np.log(c.sim_l+eps)
c["d_wk"] = np.log(c.sim_l+eps) - np.log(c.sim_e.clip(lower=0)+eps)      # Monday -> lock
c["d_late"] = np.log(c.sim_l+eps) - np.log(c.sim_f.clip(lower=0)+eps)    # Friday -> lock
c["d_it"] = c.b_l_it - c.b_e_it
c["d_oit"] = c.b_l_oit - c.b_e_oit
c["d_gt"] = c.d_it + c.d_oit
c["d_prop"] = (np.log(c.p_l+eps) - np.log(c.p_e+eps)).fillna(0)
c["d_recy"] = (c.p_l_reception_yds - c.p_e_reception_yds).fillna(0)
c["d_td"] = (c.p_l_td_prob - c.p_e_td_prob).fillna(0)
c["st_up"] = (c.b_e_st.notna() & c.b_l_st.isna()).astype(int)   # tagged early, cleared by lock
c["st_dn"] = (c.b_e_st.isna() & c.b_l_st.notna()).astype(int)
# teammates: projection freed by teammates (sum of drops of teammates' lock vs Monday), same team/week
dd = d.copy(); dd["drop"] = (dd.sim_e.clip(lower=0) - dd.sim_l.clip(lower=0))
tm = dd.groupby(["week","team"]).drop.sum()
c["tm_freed"] = [tm.get((w,t),0) for w,t in zip(c.week,c.team)] - (c.sim_e.clip(lower=0)-c.sim_l.clip(lower=0))
dd["outflip"] = (~dd.b_e_st.isin(["O","IR","D"]) & dd.b_l_st.isin(["O","IR","D"]) & (dd.sim_e>=6)).astype(int)
to = dd.groupby(["week","team"]).outflip.sum()
c["tm_newout"] = [to.get((w,t),0) for w,t in zip(c.week,c.team)]
c["pos_wr"] = (c.position=="WR").astype(int); c["pos_te"] = (c.position=="TE").astype(int)
c["sal"] = c.salary/1000; c["it"] = c.b_l_it; c["hasprop"] = c.p_l.notna().astype(int)
base = ["lsim","sal","pos_wr","pos_te","it","hasprop"]
shift = ["d_wk","d_late","d_it","d_oit","d_prop","d_recy","d_td","st_up","st_dn","tm_freed","tm_newout"]
print("candidates", len(c), "booms", c.boom.sum(), "rate %.3f" % c.boom.mean())
print("\nunivariate (all weeks): mean shift booms vs non-booms, and boom rate by tercile (low/mid/high)")
for f in shift:
    q = pd.qcut(c[f].rank(method="first"), 3, labels=False)
    rt = c.groupby(q).boom.mean().values
    print(f"{f:10s} boom {c[c.boom==1][f].mean():7.3f} non {c[c.boom==0][f].mean():7.3f}  terciles {rt.round(3)}")
def lowo(feats, C=1.0):
    p = pd.Series(index=c.index, dtype=float)
    for w in sorted(c.week.unique()):
        tr, te = c[c.week!=w], c[c.week==w]
        m = LogisticRegression(C=C, max_iter=2000).fit((tr[feats]-tr[feats].mean())/tr[feats].std(), tr.boom)
        p[te.index] = m.predict_proba((te[feats]-tr[feats].mean())/tr[feats].std())[:,1]
    return p
def split(feats, C=1.0):
    tr, te = c[c.week<=9], c[c.week>=10]
    m = LogisticRegression(C=C, max_iter=2000).fit((tr[feats]-tr[feats].mean())/tr[feats].std(), tr.boom)
    return te, m.predict_proba((te[feats]-tr[feats].mean())/tr[feats].std())[:,1], dict(zip(feats, m.coef_[0].round(2)))
def top_hits(p, k=15):  # booms among each week's top-k scored candidates
    x = c.assign(p=p).sort_values("p", ascending=False).groupby("week").head(k); return int(x.boom.sum())
print("\nLeave-week-out (10 weeks)")
for nm, f in [("lock proj only", ["lsim"]), ("base", base), ("base+shifts", base+shift)] + [(f"base+{s}", base+[s]) for s in shift]:
    p = lowo(f); te, ph, co = split(f)
    print(f"{nm:18s} AUC {roc_auc_score(c.boom,p):.3f} LL {log_loss(c.boom,p):.4f} top15/wk booms {top_hits(p):3d} | hold-out 10-13 AUC {roc_auc_score(te.boom,ph):.3f}")
te, ph, co = split(base+shift); print("\ncoefs fit 4-9:", co)
c.to_pickle("/root/boomlab/c.pkl")
