"""SEL4 fill-in study: real top-10 lineups whose core our watch pool holds (2026 wk 4-14). For each, the non-core players (fill-ins: RBs,
other WR/TE, DST) vs the fill-ins our pool put around the same core. Per player: sim mean, P(boom) = P(draw >= max(15, 4 x sal/1K)), own
(pool players' own), salary, each as a percentile among same-position players on the slate. Do winners' fill-ins rank high on anything we see pre-lock?"""
import os, sys, json, gzip, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sel_data import board
WP = "/root/gridiron-sim/data/pools"; rows = []
for w in (4, 5, 7, 8, 9, 10, 11, 12, 13, 14):
    pts, pay, top = board(w); p = json.load(open(f"{WP}/DK-2026-{w:02d}-main.json")); P = p["players"]; byname = {v["name"]: k for k, v in P.items()}
    mf = "/home/user/sel/sim_14.json.gz" if w == 14 else f"/home/user/q555r/sim_{w}.json.gz"; z = json.load(gzip.open(mf)); M = {str(q): np.asarray(s, np.float32) for q, s in zip(z["players"], z["scores"])}
    st = {}
    for i, v in P.items():
        x = M.get(i)
        if x is None: continue
        st[i] = dict(pos=v["pos"], mean=float(x.mean()), boom=float((x >= max(15.0, 4 * v["salary"] / 1000)).mean()), own=float(v.get("own") or 0), sal=v["salary"], p95=float(np.percentile(x, 95)))
    S = pd.DataFrame(st).T
    for c in ("mean", "boom", "own", "sal", "p95"): S[c + "_pct"] = S.groupby("pos")[c].rank(pct=True)
    L = [x for x in p["lineups"]]
    def core_of(ids):
        q = next((i for i in ids if P[i]["pos"] == "QB"), None)
        if q is None: return None, set()
        return q, {i for i in ids if P[i]["pos"] in ("WR", "TE") and P[i]["team"] == P[q]["team"]}
    for names in top:
        ids = [byname.get(n) for n in names]
        if None in ids: continue
        q, pc = core_of(ids)
        if q is None: continue
        same = [x for x in L if core_of(x["ids"])[0] == q and len(core_of(x["ids"])[1] & pc) >= min(2, len(pc))]
        if not same: continue
        win_fill = [i for i in ids if i != q and i not in pc]; ours = {}
        for x in same:
            for i in x["ids"]:
                if i != q and i not in pc: ours[i] = ours.get(i, 0) + 1
        for i in win_fill:
            if i in S.index: rows.append(dict(w=w, who="winner", pid=i, inpool_withcore=i in ours, share=ours.get(i, 0) / len(same), **S.loc[i].to_dict()))
        for i, k in ours.items():
            if i in S.index: rows.append(dict(w=w, who="ours", pid=i, inpool_withcore=True, share=k / len(same), **S.loc[i].to_dict()))
D = pd.DataFrame(rows); D.to_pickle("/mnt/project-files/research/sel/sel4_fill.pkl")
num = ["mean_pct", "boom_pct", "own_pct", "sal_pct", "p95_pct", "boom", "own", "sal"]
D[num] = D[num].astype(float)
print(D.groupby("who")[num + ["inpool_withcore"]].mean().round(3).to_string())
W = D[D.who == "winner"]; print("winner fill-ins:", len(W), "in our pool with that core:", round(W.inpool_withcore.mean(), 3), "mean share of core lineups that carry it:", round(W.share.mean(), 3))
print(W.groupby("pos")[["boom_pct", "mean_pct", "own_pct", "sal_pct", "inpool_withcore", "share"]].mean().round(3).to_string())
O = D[D.who == "ours"]; print("ours weighted by share:", (O[num[:5]].mul(O.share, axis=0).sum() / O.share.sum()).round(3).to_dict())
