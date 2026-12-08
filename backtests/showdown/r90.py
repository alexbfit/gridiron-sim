"""Round 90: role quotas matched to winners' rates (from R89: our near97 150 hold both QBs in ~40% of lineups vs 21-25% of
optimums, both RB1s in ~11% vs ~22%, CPT WR without own QB ~4% vs 7-9%). Variants on near97 u1 150:
base; qbcap (double-QB lineups <= 38 = 25%); rb1res (reserve 30 lineups with both RB1s); wrres (reserve 12 CPT WR, no own QB);
all3 (all three). argv season (props_synthk2) or lab <tag> (top-1% / 0.1% picks, full + 4 blocks)."""
import os, sys, pickle
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import replay
from select_lab import pick
from synth import LADDER
from near28 import near_multi
def feat(L, pl):
    pos = np.array([p["pos"] for p in pl]); team = np.array([p["team"] for p in pl]); n = len(pl)
    rk = np.array([sum(1 for q in pl if q["team"] == p["team"] and q["pos"] == p["pos"] and q["proj"] > p["proj"]) for p in pl])
    isqb = pos == "QB"; isrb1 = (pos == "RB") & (rk == 0)
    P = pos[L]; T = team[L]
    qb2 = isqb[L].sum(1) == 2
    teams = sorted(set(team)); rbt = np.stack([(isrb1[L] & (T == t)).any(1) for t in teams], 1); rb1x2 = rbt.sum(1) == 2
    ownqb = (isqb[L[:, 1:]] & (T[:, 1:] == T[:, :1])).any(1); wrnoqb = (P[:, 0] == "WR") & ~ownqb
    return qb2, rb1x2, wrnoqb
def sel(on, z, qb2, rb1x2, wrnoqb, v):
    res = []
    if v in ("rb1res", "all3"): res += pick(on, z, None, 30, min_uniq=1, mask=rb1x2)
    if v in ("wrres", "all3"): res += [j for j in pick(on, z, None, 12, min_uniq=1, mask=wrnoqb) if j not in res]
    if v in ("qbcap", "all3"):
        nq = int(qb2[res].sum()) if res else 0; q = [j for j in pick(on, z, None, 150, min_uniq=1, mask=qb2) if j not in res][:max(0, 38 - nq)]
        rest = [j for j in pick(on, z, None, 150, min_uniq=1, mask=~qb2) if j not in res]
        cand = sorted(set(q) | set(rest), key=lambda j: rank_of[j]); return res + cand[:150 - len(res)]
    rest = [j for j in pick(on, z, None, 150, min_uniq=1) if j not in res]; return res + rest[:150 - len(res)]
VS = ("base", "qbcap", "rb1res", "wrres", "all3")
if __name__ == "__main__":
    if sys.argv[1] == "lab":
        import rules as R
        tag = sys.argv[2]; z = R.load(tag); pl, X = replay.load_inputs(tag); X = X[:10000]; N = z["real_copies"].sum(); fs = feat(z["L"], pl); agg = {}
        print(tag, "shares base pool: qb2 %.2f rb1x2 %.2f wrnoqb %.2f" % tuple(f.mean() for f in fs), flush=True)
        for XX in [X] + [X[k * 2500:(k + 1) * 2500] for k in range(4)]:
            nr, _ = near_multi(XX, z["L"], fracs=(.97,)); on = np.lexsort((-z["mean"], -nr[.97].astype(float))); rank_of = np.empty(len(on), int); rank_of[on] = np.arange(len(on))
            for v in VS:
                r = np.sort(z["rank"][np.asarray(sel(on, z, *fs, v))]); agg.setdefault(v, []).append((int((r <= .01 * N).sum()), int((r <= .001 * N).sum()), int(r[0]), int(r[1])))
        for k, v in agg.items():
            a = np.array(v); print(f"{tag} {k:7} top1% {a[:,0].tolist()} mean {a[:,0].mean():.1f} | top0.1% {a[:,1].mean():.1f} | best med {int(np.median(a[:,2]))} | 2nd med {int(np.median(a[:,3]))}", flush=True)
        sys.exit()
    SEASON = int(sys.argv[1]); G = pickle.load(open(os.path.join(paths.cache("showdown"), f"props_synthk2_{SEASON}.pkl"), "rb")); res = {}
    for g, v in sorted(G.items()):
        pls = v["pl"]; order = sorted(range(len(pls)), key=lambda k: -pls[k]["proj"]); so = {k: LADDER[min(r, 19)] for r, k in enumerate(order)}
        pl = [dict(name=p["name"], pos=p["pos"], team=p["team"], sal=so[k], csal=int(1.5 * so[k]), proj=p["proj"]) for k, p in enumerate(pls)]
        L, sal = replay.enumerate_lineups(pl, 0); keep = sal >= min(42000, sal.max() - 8000); L, sal = L[keep], sal[keep]
        mu = np.array([p["proj"] for p in pl], np.float32); act = np.array([p["act"] for p in pls], np.float32)
        z = dict(L=L, sal=sal, mean=1.5 * mu[L[:, 0]] + mu[L[:, 1:]].sum(1)); A = 1.5 * act[L[:, 0]] + act[L[:, 1:]].sum(1)
        ar = np.empty(len(L), int); ar[np.argsort(-A, kind="stable")] = np.arange(1, len(L) + 1); ar[A >= A.max() - .005] = 1
        fs = feat(L, pl); nr, _ = near_multi(v["X"], L, fracs=(.97,)); on = np.lexsort((-z["mean"], -nr[.97].astype(float))); rank_of = np.empty(len(on), int); rank_of[on] = np.arange(len(on))
        res[g] = {k: int(ar[np.asarray(sel(on, z, *fs, k))].min()) for k in VS}; print(g, flush=True)
    for k in VS:
        r = np.array([res[g][k] for g in res]); print(f"{SEASON} {k:7} games {len(r)} optimum {int((r == 1).sum()):3} top10 {int((r <= 10).sum()):3} top100 {int((r <= 100).sum()):3} median {int(np.median(r))}", flush=True)
