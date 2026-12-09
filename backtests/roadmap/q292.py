"""Q292 (roadmap): field duplicates of our concentrated top 3. For each lab Sunday, seed, $3 20-max room: each top-3 lineup's actual score,
its room percentile, and the count of field entries with the exact same score (+-.005). In the top 5% of a room, exact score ties are
almost always lineup duplicates. Prize cost of splitting = prize with the tied field entries vs the same board with them removed (x4 copies)."""
import os, glob, pickle, numpy as np, pandas as pd
from q279 import selc, board, prize, d
rows = []
for f in sorted(glob.glob("/home/user/t375b/labs/lab_*.pkl")):
    lab = pickle.load(open(f, "rb")); cid = str(lab["cid"]); P = lab["P"]; keys = list(P); pos_ = {k: j for j, k in enumerate(keys)}
    me = d[d.contest_id == cid]
    if not len(me): continue
    rooms = d[(d.slate_id == me.slate_id.iloc[0]) & (d.max_per_user == 20) & (d.entry_fee == 3)]
    boards = [board(c) for c in rooms.contest_id]; boards = [b for b in boards if len(b[0]) >= 100]
    X = np.stack([np.asarray(lab["X"][k]["ss"], np.float32) for k in keys])
    act = lambda i: (P[i].get("act_fix") if P[i].get("act_fix") is not None else P[i]["act"]) or 0
    for s in (7, 11, 13, 17, 19):
        g = f"/home/user/t375p/pools/genlab_{cid}_{s}_400_avg.pkl"
        if not os.path.exists(g): continue
        L = [tuple(c) for c in pickle.load(open(g, "rb"))["cands"]]; Lj = np.array([[pos_[i] for i in c] for c in L])
        A = np.array([sum(act(i) for i in c) for c in L]); T = sum(X[Lj[:, c]] for c in range(9)).T; k3 = T.mean(0) + 3 * T.std(0)
        a3 = A[selc(L, k3, 50)[0:40:2][:3]]
        for pts, pay in boards:
            for r, a in enumerate(a3):
                tie = (np.abs(pts - a) < .005); n = int(tie.sum()); pct = float((pts > a + .005).mean())
                p_with = prize(np.full(4, a), pts, pay).sum(); p_wo = prize(np.full(4, a), pts[~tie], pay[: (~tie).sum()]).sum()
                rows.append(dict(date=str(lab["date"]), seed=s, r=r, NF=len(pts), pct=pct, ties=n, pw=p_with, po=p_wo))
df = pd.DataFrame(rows); df.to_pickle("/home/user/q182/q292.pkl")
for lo, hi in ((0, .001), (.001, .01), (.01, .05), (.05, 1)):
    g = df[(df.pct >= lo) & (df.pct < hi)]
    print(f"room pct [{lo},{hi}): n {len(g):5}  share with field ties {np.mean(g.ties > 0):.2f}  mean ties {g.ties.mean():.2f}  prize with dupes ${g.pw.sum():.0f} vs without ${g.po.sum():.0f} ({g.pw.sum()/max(g.po.sum(),1)-1:+.1%})")
print("all top-3 x4 entries: prize with dupes", round(df.pw.sum()), "without", round(df.po.sum()))
