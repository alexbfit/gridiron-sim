"""Q155: Showdown structure of real top finishers vs the field vs our 150 near97 picks, on the 53 real 2024 Showdown contests.
Attributes: captain position, team split (players from the bigger side), K / DST count, salary left, pre-lock ownership sum (SS),
SS projection sum. Our picks are graded in SS-player space via the name map."""
import os, sys, collections, pickle
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "showdown"))
import numpy as np
import replay
from select_lab import pick
from near28 import near_multi
import sdload
G = pickle.load(open(os.path.join(paths.cache("showdown"), "props_synthk2_2024.pkl"), "rb"))
def f(x):
    try: return float(x)
    except (ValueError, TypeError): return 0.0
def attrs(lu, ss, sal_of, pos_of):
    team = np.array([r["team"] for r in ss]); own = np.array([f(r["proj_own_mme"]) for r in ss]); pj = np.array([f(r["proj"]) for r in ss])
    t = team[lu]; big = np.maximum((t == t[:, :1]).sum(1), 6 - (t == t[:, :1]).sum(1))
    pos = np.array([pos_of.get(i, "?") for i in range(len(ss))])[lu]
    sal = np.array([sal_of.get(i, 0) for i in range(len(ss))]); s = 1.5 * sal[lu[:, 0]] + sal[lu[:, 1:]].sum(1)
    return dict(split=big, cpt_pos=pos[:, 0], nK=(pos == "K").sum(1), nDST=(pos == "DST").sum(1), sal_left=50000 - s, own=own[lu].sum(1), proj=1.5 * pj[lu[:, 0]] + pj[lu[:, 1:]].sum(1))
acc = collections.defaultdict(lambda: collections.defaultdict(list)); done = {}
for z in sdload.load():
    if not z.get("g"): continue
    v = G[z["g"]]; ss = z["ss"]; keepk = [k for k in range(len(v["pl"])) if k in z["map"]]
    pidlast = {r["pid"]: i for i, r in enumerate(ss)}; sal_of, pos_of, idx = {}, {}, []
    for k in keepk:
        p = v["pl"][k]; nm = ss[z["map"][k]]["name"]; rows = [i for i, r in enumerate(ss) if r["name"] == nm and r["team"] == ss[z["map"][k]]["team"]]
        sal = min(int(ss[i]["salary"]) for i in rows)
        for i in rows: sal_of[pidlast[ss[i]["pid"]]] = sal; pos_of[pidlast[ss[i]["pid"]]] = p["pos"]
        idx.append(pidlast[ss[rows[0]]["pid"]])
    # field: positions only known for our mapped players; others marked "?"
    if z["g"] not in done:
        pl = [dict(name=v["pl"][k]["name"], pos=v["pl"][k]["pos"], team=v["pl"][k]["team"], sal=sal_of[idx[j]], csal=int(1.5 * sal_of[idx[j]]), proj=v["pl"][k]["proj"]) for j, k in enumerate(keepk)]
        L, sal = replay.enumerate_lineups(pl, 0); keep = sal >= min(42000, sal.max() - 8000); L = L[keep]
        mu = np.array([p["proj"] for p in pl]); zz = dict(L=L, sal=sal[keep], mean=1.5 * mu[L[:, 0]] + mu[L[:, 1:]].sum(1))
        nr, _ = near_multi(v["X"][:, keepk], L, fracs=(.97,)); o = np.lexsort((-zz["mean"], -nr[.97].astype(float)))
        ours = np.array(idx)[L[np.asarray(pick(o, zz, None, 150, min_uniq=1))]]; done[z["g"]] = ours
    ours = done[z["g"]]; lu = z["lu"]; n = len(lu); q = max(10, int(.01 * n))
    for lab, arr in (("field", lu), ("top1%", lu[:q]), ("top10", lu[:10]), ("ours", ours)):
        A = attrs(arr, ss, sal_of, pos_of)
        for k, a in A.items(): acc[lab][k].append(a)
for k in ("split", "nK", "nDST", "sal_left", "own", "proj"):
    print(f"{k:9}", "  ".join(f"{lab} {np.mean(np.concatenate(acc[lab][k])):8.2f}" for lab in ("field", "top1%", "top10", "ours")))
for lab in ("field", "top1%", "top10", "ours"):
    c = collections.Counter(np.concatenate(acc[lab]["cpt_pos"]).tolist()); tot = sum(c.values())
    print(f"CPT pos {lab:6}", "  ".join(f"{p} {c[p] / tot:.0%}" for p in ("QB", "RB", "WR", "TE", "K", "DST", "?")))
for lab in ("field", "top1%", "top10", "ours"):
    c = collections.Counter(np.concatenate(acc[lab]["split"]).tolist()); tot = sum(c.values())
    print(f"split {lab:6}", "  ".join(f"{s}-{6 - s} {c[s] / tot:.0%}" for s in (3, 4, 5, 6)))
