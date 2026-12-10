"""Round 81 (queue Q46 / Q53): Showdown 1-3 entries. argv: lab | synthc <season> | synthk <season>.
Picks of 3: top3 (straight near97, u1), cpt3 (distinct captains), six3 (distinct 6-player sets), mix (#1 near97, #1 p99,
#1 near97 with a captain not used yet), bag3 (lineups most often in the near97 top-3 over 20 bootstrap resamples of the
draws). Also overlap of the near97 top-3 across 4 draw blocks. Metric: best real rank of the 3."""
import os, sys, pickle, collections
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import replay, rules as R
from near28 import near_multi
from synth import LADDER
def picks3(X, z, rng):
    L = z["L"]; nr, p99 = near_multi(X, L, fracs=(.97,)); on = np.lexsort((-z["mean"], -nr[.97].astype(float))); op = np.argsort(-p99)
    out = {"top3": [int(j) for j in on[:3]]}
    c, q = set(), []
    for j in on:
        if L[j, 0] in c: continue
        c.add(L[j, 0]); q.append(int(j))
        if len(q) == 3: break
    out["cpt3"] = q
    s6, q = set(), []
    for j in on:
        k = frozenset(int(x) for x in L[j])
        if k in s6: continue
        s6.add(k); q.append(int(j))
        if len(q) == 3: break
    out["six3"] = q
    m = [int(on[0])]; m.append(next(int(j) for j in op if int(j) not in m)); m.append(next(int(j) for j in on if L[j, 0] not in {L[k, 0] for k in m}))
    out["mix"] = m
    cnt = collections.Counter()
    sub = on[:300]
    for _ in range(20):
        Xb = X[rng.integers(0, len(X), len(X))]; T = replay.lscores(Xb, L[sub]); best = T.max(1, keepdims=True)
        sc = (T >= .97 * best).sum(0); o = np.lexsort((-z["mean"][sub], -sc)); cnt.update(int(sub[j]) for j in o[:3])
    out["bag3"] = [j for j, _ in cnt.most_common(3)]
    return out, set(out["top3"])
rng = np.random.default_rng(81); res = collections.defaultdict(list); ov = []
def run(z, X, ar):
    blocks = [X[k * len(X) // 4:(k + 1) * len(X) // 4] for k in range(4)]; tops = []
    for Xb in [X] + blocks:
        o, t = picks3(Xb, z, rng); tops.append(t)
        for k, p in o.items(): res[k].append(int(ar[p].min()))
    ov.append(np.mean([len(tops[i] & tops[j]) / 3 for i in range(1, 5) for j in range(i + 1, 5)]))
if sys.argv[1] == "lab":
    for tag in ("2026-12-03", "2026-12-07"):
        z = R.load(tag); pl, X = replay.load_inputs(tag); run(z, X[:10000], z["rank"])
        print(tag, {k: v[-5:] for k, v in res.items()}, "top-3 block overlap", round(ov[-1], 2), flush=True)
else:
    G = pickle.load(open(os.path.join(paths.cache("showdown"), f"props_{sys.argv[1]}_{sys.argv[2]}.pkl"), "rb"))
    for g, v in sorted(G.items()):
        pls = v["pl"]; order = sorted(range(len(pls)), key=lambda k: -pls[k]["proj"]); so = {k: LADDER[min(r, 19)] for r, k in enumerate(order)}
        pl = [dict(name=p["name"], pos=p["pos"], team=p["team"], sal=so[k], csal=int(1.5 * so[k]), proj=p["proj"]) for k, p in enumerate(pls)]
        L, sal = replay.enumerate_lineups(pl, 0); keep = sal >= min(42000, sal.max() - 8000); L, sal = L[keep], sal[keep]
        mu = np.array([p["proj"] for p in pl], np.float32); act = np.array([p["act"] for p in pls], np.float32)
        z = dict(L=L, sal=sal, mean=1.5 * mu[L[:, 0]] + mu[L[:, 1:]].sum(1)); A = 1.5 * act[L[:, 0]] + act[L[:, 1:]].sum(1)
        ar = np.empty(len(L), int); ar[np.argsort(-A, kind="stable")] = np.arange(1, len(L) + 1); ar[A >= A.max() - .005] = 1
        run(z, v["X"], ar)
    for k, v in res.items():
        x = np.array(v).reshape(-1, 5); f, b = x[:, 0], x[:, 1:].ravel()
        print(f"{sys.argv[1]} {sys.argv[2]} {k:5} full: optimum {int((f == 1).sum())} top10 {int((f <= 10).sum())} top100 {int((f <= 100).sum())} median {int(np.median(f))} | blocks: top10 {int((b <= 10).sum())} median {int(np.median(b))}")
    print("mean top-3 overlap across blocks", round(float(np.mean(ov)), 2), "games", len(ov))
