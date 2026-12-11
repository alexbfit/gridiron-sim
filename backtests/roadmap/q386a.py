"""Q386a: dump per-contest user summaries (hashed username, entries, SaberSim sim_roi, realized profit) for every downloaded NFL classic board."""
import json, gzip, os, hashlib, pandas as pd
from multiprocessing import Pool
ix = pd.read_csv("/home/user/lb/contests_index.csv"); ix = ix[(ix.sport.str.lower() == "nfl") & (ix.game_type == "Classic")]
def one(r):
    f = f"/home/user/lb/leaderboards/nfl/contest_{r[0]}.json.gz"
    if not os.path.exists(f): return []
    try: us = json.load(gzip.open(f)).get("user_summary") or []
    except Exception: return []
    return [(r[0], hashlib.sha1(u["username"].encode()).hexdigest()[:12], u["count"], u.get("sim_roi"), u.get("total_profit"), u.get("total_payout"), u.get("average_rank")) for u in us]
if __name__ == "__main__":
    rows = []
    with Pool(2) as p:
        for x in p.imap_unordered(one, list(zip(ix.contest_id)), chunksize=8): rows += x
    df = pd.DataFrame(rows, columns=["contest_id", "u", "n", "sim_roi", "profit", "payout", "avg_rank"]); df.to_pickle("/home/user/q182/q386_users.pkl"); print(len(df), df.contest_id.nunique(), df.u.nunique())
