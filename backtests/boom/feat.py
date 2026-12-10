import sys, json, pandas as pd, numpy as np
R = "backtests/boom/raw"
def L(n): return pd.read_json(f"{R}/{n}.jsonl.gz", lines=True, compression="gzip")
v = pd.read_pickle(f"{R}/../ver.pkl")
v["comp"] = v.components.apply(lambda c: c if isinstance(c, dict) else (json.loads(c) if isinstance(c,str) else {}))
v = v.sort_values("updated_at")
K = ["slate_id","site_player_id"]
def fl(m, f):
    g = v[v.method==m].groupby(K)
    return g.first().add_suffix(f"_{m}_e") if f=="e" else g.last().add_suffix(f"_{m}_l")
# value at ~Friday 9am ET-ish: last snapshot with hrs >= 52
def at(m, hmin):
    x = v[(v.method==m)&(v.hrs>=hmin)].groupby(K).last()
    return x
rows = []
sim_e, sim_l = v[v.method=="sim"].groupby(K).first(), v[v.method=="sim"].groupby(K).last()
b_e, b_l = v[v.method=="baseline"].groupby(K).first(), v[v.method=="baseline"].groupby(K).last()
p = v[v.method=="props"]; p_e, p_l = p.groupby(K).first(), p.groupby(K).last()
sim_f = at("sim", 52)
d = sim_l[["week","player_id","player_name","position","team","salary","mean","hrs"]].rename(columns={"mean":"sim_l","hrs":"hrs_l"})
d["sim_e"] = sim_e["mean"]; d["sim_f"] = sim_f["mean"]
for nm, src in [("b_e", b_e), ("b_l", b_l)]:
    d[nm] = src["mean"]
    cc = src.comp.reindex(d.index)
    d[nm+"_it"] = cc.apply(lambda c: c.get("implied_total") if isinstance(c, dict) else np.nan)
    d[nm+"_oit"] = cc.apply(lambda c: c.get("opp_implied_total") if isinstance(c, dict) else np.nan)
    d[nm+"_st"] = cc.apply(lambda c: c.get("status") if isinstance(c, dict) else None)
for nm, src in [("p_e", p_e), ("p_l", p_l)]:
    d[nm] = src["mean"].reindex(d.index)
    cc = src.comp.reindex(d.index)
    for ln in ["receptions","reception_yds","rush_yds","td_prob"]:
        d[f"{nm}_{ln}"] = cc.apply(lambda c, ln=ln: (c.get("td_prob") if ln=="td_prob" else (c.get("lines") or {}).get(ln)) if isinstance(c, dict) else np.nan)
d = d.reset_index()
sal = L("salaries")[["slate_id","site_player_id","game_id","projected_ownership","opponent","status"]]
d = d.merge(sal, on=K, how="left")
st = L("player_game_stats"); st = st[st.season_type=="REG"] if "season_type" in st else st
act = st.groupby(["player_id","week"]).dk_points.sum()
d["actual"] = [act.get((pid, w), 0.0) for pid, w in zip(d.player_id, d.week)]
d["played"] = [(pid, w) in act.index for pid, w in zip(d.player_id, d.week)]
sn = L("player_snaps"); sn = sn[sn.season_type=="REG"] if "season_type" in sn else sn
def prior(df, col, pid, w, k=3):
    x = df[(df.player_id==pid)&(df.week<w)].sort_values("week").tail(k)[col]
    return x.mean() if len(x) else np.nan
snp = sn.groupby("player_id"); stp = st.groupby("player_id")
def pr(g, pid, w, col):
    try: x = g.get_group(pid)
    except KeyError: return np.nan
    x = x[x.week<w].sort_values("week").tail(3)[col]
    return x.mean() if len(x) else np.nan
d["snap3"] = [pr(snp, p_, w, "offense_pct") for p_, w in zip(d.player_id, d.week)]
d["tgt3"] = [pr(stp, p_, w, "targets") for p_, w in zip(d.player_id, d.week)]
d["car3"] = [pr(stp, p_, w, "carries") for p_, w in zip(d.player_id, d.week)]
d.to_pickle("/root/boomlab/feat.pkl")
print(d.shape, d.player_id.isna().mean(), d.played.mean())
print(d[["sim_e","sim_f","sim_l","b_e_it","b_l_it","p_e","p_l","projected_ownership","snap3","tgt3"]].describe().T[["count","mean"]])
