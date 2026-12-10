import pandas as pd, numpy as np
d = pd.read_pickle("/root/boomlab/d.pkl")
d["opp3"] = d.tgt3.fillna(0) + d.car3.fillna(0)
d["hasprop"] = d.p_l.notna()
d["out_l"] = d.b_l_st.isin(["O","IR","D","PUP","SUS","OUT"]) | (d.sim_l <= 0.05)
tr, te = d[d.week<=9], d[d.week>=10]
rules = {
 "not out at lock": lambda x: ~x.out_l,
 "proj>=3": lambda x: x.sim_l>=3,
 "proj>=4": lambda x: x.sim_l>=4,
 "proj>=5": lambda x: x.sim_l>=5,
 "snap3>=.35 or proj>=6": lambda x: (x.snap3>=.35)|(x.sim_l>=6),
 "proj>=4 or snap3>=.5": lambda x: (x.sim_l>=4)|(x.snap3>=.5),
 "proj>=3 and not out": lambda x: (x.sim_l>=3)&~x.out_l,
 "proj>=4 and not out": lambda x: (x.sim_l>=4)&~x.out_l,
 "has prop or proj>=5": lambda x: x.hasprop|(x.sim_l>=5),
 "has prop or proj>=4": lambda x: x.hasprop|(x.sim_l>=4),
 "has prop": lambda x: x.hasprop,
}
print(f"{'rule':28s} {'fit kept':>8s} {'fit recall':>10s} {'hold kept':>9s} {'hold recall':>11s} {'hold booms':>10s} {'per wk':>6s}")
for k, f in rules.items():
    a, b = f(tr), f(te)
    print(f"{k:28s} {a.mean():8.2f} {tr[a].boom.sum()/tr.boom.sum():10.2f} {b.mean():9.2f} {te[b].boom.sum()/te.boom.sum():11.2f} {te[b].boom.sum():4d}/{te.boom.sum():3d} {b.sum()/4:6.0f}")
m = d[d.sim_l>=4]
print("\nmissed booms with proj<4 (all weeks):"); print(d[(d.boom==1)&(d.sim_l<4)][["week","player_name","position","salary","sim_e","sim_l","act","snap3","b_l_st"]].sort_values("act",ascending=False).head(15).to_string())
