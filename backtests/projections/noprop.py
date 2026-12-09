import pandas as pd, numpy as np, glob, sys
sys.path.insert(0, "/home/user/gridiron-sim/jobs"); from common import norm_name
M = pd.read_pickle("/home/user/work/pw.pkl")
G = pd.read_csv("/home/user/ext/games.csv"); G = G[(G.game_type == "REG")&(G.season>=2024)]
dates = G.groupby(["season","week"]).gameday.agg(lambda s: s.mode().iloc[0])
SS="/home/user/ss/backtests/fields/sabersim/nfl/players/"; fs=glob.glob(SS+"*.csv.gz")
rows=[]
for (y,w),dt in dates.items():
    sun=pd.Timestamp(dt); cand=[]
    for off in range(7):
        ds=(sun+pd.Timedelta(days=off)).strftime("%Y-%m-%d"); cand=[f for f in fs if f.split("/")[-1].startswith(ds) and "Main" in f]
        if cand: break
    if not cand: continue
    s=pd.read_csv(cand[0]); s["season"]=y; s["week"]=w; s["key"]=s.name.astype(str).map(norm_name); rows.append(s)
S=pd.concat(rows); S=S[S.proj>0]
ST=[]
for y in (2024,2025,2026):
    d=pd.read_csv(f"/home/user/ext/spw{y}.csv.gz",low_memory=False); d=d[d.season_type=="REG"]; d["key"]=d.player_display_name.fillna(d.player_name).fillna("").astype(str).map(norm_name); ST.append(d)
ST=pd.concat(ST)
f=lambda d,c: d[c].fillna(0)
ST["dk"]=(.04*f(ST,"passing_yards")+4*f(ST,"passing_tds")-f(ST,"passing_interceptions")+.1*f(ST,"rushing_yards")+6*f(ST,"rushing_tds")+f(ST,"receptions")+.1*f(ST,"receiving_yards")+6*f(ST,"receiving_tds")-f(ST,"sack_fumbles_lost")-f(ST,"rushing_fumbles_lost")-f(ST,"receiving_fumbles_lost")+2*(f(ST,"passing_2pt_conversions")+f(ST,"rushing_2pt_conversions")+f(ST,"receiving_2pt_conversions"))+6*f(ST,"special_teams_tds")+3*(f(ST,"passing_yards")>=300)+3*(f(ST,"rushing_yards")>=100)+3*(f(ST,"receiving_yards")>=100))
ST.to_pickle("/home/user/work/st.pkl")
X=S.merge(ST[["season","week","key","player_id","position","dk","game_id"]],on=["season","week","key"],how="inner")
X=X[X.position.isin(["QB","RB","WR","TE"])]
X=X.merge(M[["season","week","key","live"]],on=["season","week","key"],how="left")
X["hasp"]=X.live.notna()
X["slot"]=pd.cut(X.proj,[0,4,8,12,16,40])
print(X.groupby(["season","hasp"]).size().unstack())
print(X.groupby(["season","slot","hasp"],observed=True).size().unstack())
print("own sum", X.groupby(["season","hasp"]).proj_own_mme.sum().unstack())
X["val"]=X.proj/X.salary*1000
print(X[X.season<2026].groupby("hasp")[["proj","val","proj_own_mme","dk"]].mean())
X.to_pickle("/home/user/work/ssx.pkl")
