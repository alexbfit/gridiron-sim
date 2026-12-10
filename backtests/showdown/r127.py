"""Round 127 (Q104 + Q95). 150: near97 vs kres3 / kres5 (3 / 5 of the 150 reserved for the best near97 lineups with a K captain).
3 entries: near97 top 3 vs script3 (draws split in thirds by the team-offense margin; best near97 lineup of each third, distinct).
props_synthk2, R98 fitted pricing; optimum / top-10 / top-100 and P(set has a top 3) in sampled 1K and 65K fields (3 seeds).
argv season | lab <tag>."""
import os, sys, pickle, zlib
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import replay, price_fit
from select_lab import pick
from near28 import near_multi
def sels(X, z, pl):
    L = z["L"]; nr, _ = near_multi(X, L, fracs=(.97,)); on = np.lexsort((-z["mean"], -nr[.97].astype(float))); pos = np.array([p["pos"] for p in pl])
    s = {"near97": pick(on, z, None, 150, min_uniq=1), "near97 top3": pick(on, z, None, 3, min_uniq=1)}
    kc = pos[L[:, 0]] == "K"
    for n in (3, 5):
        r = pick(on, z, None, n, min_uniq=1, mask=kc); s[f"kres{n}"] = r + [j for j in s["near97"] if j not in r][:150 - len(r)]
    tm = sorted({p["team"] for p in pl}); off = lambda t: X[:, [i for i, p in enumerate(pl) if p["team"] == t and p["pos"] in ("QB", "RB", "WR", "TE")]].sum(1)
    mg = off(tm[0]) - off(tm[1]); q = np.quantile(mg, [1 / 3, 2 / 3]); out = []
    for m in (mg <= q[0], (mg > q[0]) & (mg <= q[1]), mg > q[1]):
        n2, _ = near_multi(X[m], L, fracs=(.97,)); o2 = np.lexsort((-z["mean"], -n2[.97].astype(float)))
        out.append(next(int(j) for j in o2 if int(j) not in out))
    s["script3"] = out
    return s
if __name__ == "__main__":
    if sys.argv[1] == "lab":
        import rules as R
        tag = sys.argv[2]; z = R.load(tag); pl, X = replay.load_inputs(tag); X = X[:10000]; N = z["real_copies"].sum(); agg = {}
        for XX in [X] + [X[k * 2500:(k + 1) * 2500] for k in range(4)]:
            for k, p in sels(XX, z, pl).items():
                r = np.sort(z["rank"][np.asarray(p)]); agg.setdefault(k, []).append((int((r <= .01 * N).sum()), int((r <= .001 * N).sum()), int(r[0])))
        for k, v in agg.items():
            a = np.array(v); print(f"{tag} {k:12} top1% {a[:,0].tolist()} mean {a[:,0].mean():.1f} | top0.1% {a[:,1].mean():.1f} | best per block {a[:,2].tolist()}", flush=True)
        sys.exit()
    SEASON = int(sys.argv[1]); G = pickle.load(open(os.path.join(paths.cache("showdown"), f"props_synthk2_{SEASON}.pkl"), "rb")); acc = {}
    for g, v in sorted(G.items()):
        pls = v["pl"]; so = price_fit.price(pls, zlib.crc32(g.encode()))
        pl = [dict(name=p["name"], pos=p["pos"], team=p["team"], sal=so[k], csal=int(1.5 * so[k]), proj=p["proj"]) for k, p in enumerate(pls)]
        L, sal = replay.enumerate_lineups(pl, 0); keep = sal >= min(42000, sal.max() - 8000); L, sal = L[keep], sal[keep]
        mu = np.array([p["proj"] for p in pl], np.float32); act = np.array([p["act"] for p in pls], np.float32)
        z = dict(L=L, sal=sal, mean=1.5 * mu[L[:, 0]] + mu[L[:, 1:]].sum(1)); A = 1.5 * act[L[:, 0]] + act[L[:, 1:]].sum(1)
        ar = np.empty(len(L), int); ar[np.argsort(-A, kind="stable")] = np.arange(1, len(L) + 1); ar[A >= A.max() - .005] = 1
        lg = (z["mean"] - z["mean"].max()) / 4.0 - (50000 - sal) / 1000 * 1.0; pf = np.exp(lg - lg.max()); pf /= pf.sum()
        S = sels(v["X"], z, pl)
        for k, p in S.items():
            a = acc.setdefault(k, collections.Counter()) if False else acc.setdefault(k, {}); r = int(ar[np.asarray(p)].min())
            a["opt"] = a.get("opt", 0) + (r == 1); a["t10"] = a.get("t10", 0) + (r <= 10); a["t100"] = a.get("t100", 0) + (r <= 100); a["n"] = a.get("n", 0) + 1
            for NF in (1000, 65000):
                for s in range(3):
                    cnt = np.bincount(np.random.default_rng(100 * s + 3).choice(len(pf), size=NF, p=pf), minlength=len(pf)); fA = np.sort(np.repeat(A, cnt))[::-1]
                    above = np.searchsorted(-fA, -A[np.asarray(p)] - 0.005, side="right"); a[f"t3_{NF}"] = a.get(f"t3_{NF}", 0) + int((above < 3).any()) / 3
        print(g, flush=True)
    for k, a in acc.items():
        print(f"{SEASON} {k:12} games {a['n']} optimum {a['opt']} top10 {a['t10']} top100 {a['t100']} | P(top-3) 1K {a['t3_1000'] / a['n']:.4f} 65K {a['t3_65000'] / a['n']:.4f}", flush=True)
