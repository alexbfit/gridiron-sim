import gzip, json, sys, collections, datetime as dt
import pandas as pd, numpy as np
R = sys.argv[1]
def L(n): return pd.read_json(f"{R}/{n}.jsonl.gz", lines=True, compression="gzip")
sl = L("slates"); sl = sl[(sl.week>=4)&(sl.week<=13)]
def lock(w):
    d = pd.Timestamp("2026-10-04", tz="UTC") + pd.Timedelta(days=7*(w-4))
    return d + pd.Timedelta(hours=17 if w <= 7 else 18)
sl["lock_t"] = sl.week.map(lock)
h = L("hist"); lv = L("live")
cols = ["slate_id","site_player_id","player_id","player_name","position","team","salary","method","mean","components","updated_at"]
v = pd.concat([h[cols], lv[cols]], ignore_index=True)
v["updated_at"] = pd.to_datetime(v.updated_at, utc=True, format="mixed")
v = v.merge(sl[["slate_id","week","lock_t"]], on="slate_id")
v = v[v.updated_at < v.lock_t].drop_duplicates(["slate_id","site_player_id","method","updated_at"])
v["hrs"] = (v.lock_t - v.updated_at).dt.total_seconds()/3600
v.to_pickle(f"{R}/../ver.pkl")
print(v.groupby(["week","method"]).agg(n=("mean","size"), first_h=("hrs","max"), last_h=("hrs","min")).to_string())
