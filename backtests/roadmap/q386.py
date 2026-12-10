"""Q386: does a room's shark share (users in the top decile of SaberSim sim_roi in the OTHER season, >= 10 contests) predict our room multiple? q310.pkl seed 7 rank-order arms, $3 20-max rooms, main + early + sunmon."""
import pandas as pd, numpy as np
df = pd.read_pickle("/home/user/q182/q310.pkl"); rm = pd.read_pickle("/home/user/q182/q386_rooms.pkl"); rm["cid"] = rm.cid.astype(str)
r = df[df.arm.isin(["r_top20", "r_t3x4+8"]) & (df.kind != "afternoon")].copy(); r["cid"] = r.cid.astype(str); r = r.merge(rm.drop(columns="yr"), on="cid", how="inner"); r["m"] = r.prize / r.cost
print("rooms matched", r[r.arm == "r_top20"].shape[0])
for arm, g in r.groupby("arm"):
    for y, h in g.groupby("yr"):
        h = h.copy(); h["sz"] = np.log(h.NF)
        # within-slate comparison: demean by date so slate luck cancels
        for c in ("shark", "shark20", "maxent"):
            h[c + "_d"] = h[c] - h.groupby("date")[c].transform("mean")
        h["m_d"] = h.m - h.groupby("date").m.transform("mean")
        q = pd.qcut(h.shark.rank(method="first"), 3, labels=["low", "mid", "high"])
        tab = " ".join(f"{k} {hh.prize.sum()/hh.cost.sum()-1:+.0%}" for k, hh in h.groupby(q, observed=True))
        X = np.c_[np.ones(len(h)), h.shark_d, h.sz - h.groupby("date").sz.transform("mean")]; b = np.linalg.lstsq(X, h.m_d, rcond=None)[0]
        sp = pd.Series(h.m_d.values).corr(pd.Series(h.shark_d.values), method="spearman")
        print(f"{arm:9} {y} rooms {len(h):3d} | ROI by shark tercile: {tab} | within-slate slope per +10pt shark {b[1]*.1:+.2f} mult (size-adj), spearman {sp:+.2f}")
