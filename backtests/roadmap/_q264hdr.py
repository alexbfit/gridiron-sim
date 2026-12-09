import os, sys, json, gzip, pickle, numpy as np, pandas as pd
import sys; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
C = paths.cache("weekly"); LB = "/home/user/lb"
idx = pd.read_csv(f"{LB}/contests_index.csv", dtype={"contest_id": str})
idx = idx[(idx.game_type == "Classic") & idx.slate_name.str.contains("Main") & idx.date.str.startswith("2026-") & (idx.max_per_user == 20) & (idx.entry_fee == 3)]
idx["W"] = ((pd.to_datetime(idx.date) - pd.Timestamp("2026-09-13")).dt.days // 7 + 1)
def prize(ours, pts, pay):
    allp = np.sort(np.concatenate([pts, ours]))[::-1]; pay = np.concatenate([pay, np.zeros(len(ours) + 5)]); cp = np.concatenate([[0], np.cumsum(pay)])
    above = np.searchsorted(-allp, -ours - .005, side="left"); tie = np.searchsorted(-allp, -ours + .005, side="right") - above
    return (cp[above + tie] - cp[above]) / tie
I = np.arange(20); ARMS = {"top20": I, "t3x4+8": np.r_[np.tile(I[:3], 4), I[3:11]]}
rows = []
