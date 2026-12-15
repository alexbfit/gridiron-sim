"""Q403: are Early / Sun-Mon / Afternoon $3 20-max fields softer than main? Shark share (q386 tags, other-season), regular share and max-entry share by slate kind and season; plus the field's mean SaberSim sim_roi per entry."""
import pandas as pd, numpy as np
rm = pd.read_pickle("/home/user/q182/q386_rooms.pkl"); ix = pd.read_csv("/home/user/lb/contests_index.csv")[["contest_id", "slate_name"]]; rm = rm.merge(ix, left_on="cid", right_on="contest_id")
rm["kind"] = rm.slate_name.str.extract(r"- (.*)$")[0]
U = pd.read_pickle("/home/user/q182/q386_users.pkl"); U = U[U.contest_id.isin(rm.cid)]; sr = U.groupby("contest_id").apply(lambda g: np.average(g.sim_roi.fillna(0), weights=g.n)).rename("fsr")
rm = rm.join(sr, on="cid")
t = rm[rm.kind.isin(["Main", "Early Only", "Sun-Mon", "Afternoon Only"])].groupby(["kind", "yr"]).agg(rooms=("cid", "size"), NF=("NF", "median"), shark=("shark", "mean"), maxent=("maxent", "mean"), regular=("regular", "mean"), fsr=("fsr", "mean"))
print(t.round(3).to_string())
