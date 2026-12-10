"""Round 113 (Q96 + Q99 + Q94): ranking by exact optimum share (near100, tie near99), captain-by-ceiling (top 6 captains by
1.5x p99, 25 lineups each in near97 order), and 3-entry ceiling tie-breaks (near97 top 20 -> 3 highest p99 / p99.9 lineups).
argv: season (props_synthk2, 65K sampled field) | lab <tag>."""
import os, sys, json, pickle
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import replay
from select_lab import pick
from synth import LADDER
def sels(X, z):
    L = z["L"]; S = X.shape[0]; best = np.full(S, -1e9, np.float32)
    for a in range(0, len(L), 8000): best = np.maximum(best, replay.lscores(X, L[a:a + 8000]).max(1))
    n97 = np.zeros(len(L)); n99 = np.zeros(len(L)); n100 = np.zeros(len(L)); p99 = np.zeros(len(L)); p999 = np.zeros(len(L))
    for a in range(0, len(L), 8000):
        T = replay.lscores(X, L[a:a + 8000]); n97[a:a + 8000] = (T >= .97 * best[:, None]).sum(0); n99[a:a + 8000] = (T >= .99 * best[:, None]).sum(0)
        n100[a:a + 8000] = (T >= best[:, None] - 1e-4).sum(0); p99[a:a + 8000] = np.percentile(T, 99, axis=0); p999[a:a + 8000] = np.percentile(T, 99.9, axis=0)
    on = np.lexsort((-z["mean"], -n97)); oo = np.lexsort((-n97, -n99, -n100)); s = {}
    s["base150"] = pick(on, z, None, 150, min_uniq=1); s["opt150"] = pick(oo, z, None, 150, min_uniq=1)
    cp = {c: np.percentile(1.5 * X[:, c], 99) for c in set(L[:, 0].tolist())}; top = sorted(cp, key=lambda c: -cp[c])[:6]; out = []
    for c in top: out += pick(on, z, None, 25, min_uniq=1, mask=L[:, 0] == c)
    s["cptceil150"] = (out + [j for j in s["base150"] if j not in out])[:150]
    s["base3"] = pick(on, z, None, 3, min_uniq=1); s["opt3"] = pick(oo, z, None, 3, min_uniq=1)
    t20 = pick(on, z, None, 20, min_uniq=1)
    for nm, key in (("p99tie3", p99), ("p999tie3", p999)):
        o2 = sorted(t20, key=lambda j: -key[j]); s[nm] = pick(np.array(o2), z, None, 3, min_uniq=1)
    return s
if __name__ == "__main__":
    if sys.argv[1] == "lab":
        import rules as R
        tag = sys.argv[2]; z = R.load(tag); pl, X = replay.load_inputs(tag); X = X[:10000]; N = z["real_copies"].sum(); agg = {}
        for XX in [X] + [X[k * 2500:(k + 1) * 2500] for k in range(4)]:
            for k, p in sels(XX, z).items():
                r = np.sort(z["rank"][np.asarray(p)]); agg.setdefault(k, []).append((int((r <= .01 * N).sum()), int((r <= .001 * N).sum()), int(r[0]), int(r[min(1, len(r) - 1)])))
        for k, v in agg.items():
            a = np.array(v); print(f"{tag} {k:10} top1% {a[:,0].tolist()} mean {a[:,0].mean():.1f} | top0.1% {a[:,1].mean():.1f} | best med {int(np.median(a[:,2]))} | 2nd med {int(np.median(a[:,3]))} | best per block {a[:,2].tolist()}", flush=True)
        sys.exit()
    SEASON = int(sys.argv[1]); NF = 65000
    T3 = json.load(open(os.path.join(paths.cache("showdown/2026-12-03"), "payouts.json"))); PAY = np.zeros(int(NF * 1.2)); ps = NF / 65666
    for a_, b_, v_ in T3: PAY[int(round((a_ - 1) * ps)):int(round(b_ * ps))] = v_
    CUM = np.concatenate([[0], np.cumsum(PAY)])
    G = pickle.load(open(os.path.join(paths.cache("showdown"), f"props_synthk2_{SEASON}.pkl"), "rb")); res = {}
    for g, v in sorted(G.items()):
        pls = v["pl"]; order = sorted(range(len(pls)), key=lambda k: -pls[k]["proj"]); so = {k: LADDER[min(r, 19)] for r, k in enumerate(order)}
        pl = [dict(name=p["name"], pos=p["pos"], team=p["team"], sal=so[k], csal=int(1.5 * so[k]), proj=p["proj"]) for k, p in enumerate(pls)]
        L, sal = replay.enumerate_lineups(pl, 0); keep = sal >= min(42000, sal.max() - 8000); L, sal = L[keep], sal[keep]
        mu = np.array([p["proj"] for p in pl], np.float32); act = np.array([p["act"] for p in pls], np.float32)
        z = dict(L=L, sal=sal, mean=1.5 * mu[L[:, 0]] + mu[L[:, 1:]].sum(1)); A = 1.5 * act[L[:, 0]] + act[L[:, 1:]].sum(1)
        ar = np.empty(len(L), int); ar[np.argsort(-A, kind="stable")] = np.arange(1, len(L) + 1); ar[A >= A.max() - .005] = 1
        lg = (z["mean"] - z["mean"].max()) / 4.0 - (50000 - sal) / 1000 * 1.0; pf = np.exp(lg - lg.max()); pf /= pf.sum()
        cnt = np.bincount(np.random.default_rng(75).choice(len(pf), size=NF, p=pf), minlength=len(pf)); fA = np.sort(np.repeat(A, cnt))[::-1]
        above = np.searchsorted(-fA, -A - 0.005, side="right"); tie = np.searchsorted(-fA, -A + 0.005, side="right") - above
        prize = (CUM[np.minimum(above + tie + 1, len(CUM) - 1)] - CUM[np.minimum(above, len(CUM) - 1)]) / (tie + 1)
        res[g] = {k: (int(ar[p].min()), float(prize[p].sum()) / len(p), int((above[p] < 3).any())) for k, p in sels(v["X"], z).items()}; print(g, flush=True)
    for k in next(iter(res.values())):
        r = np.array([res[g][k][0] for g in res]); pz = np.array([res[g][k][1] for g in res]); t3 = sum(res[g][k][2] for g in res)
        print(f"{SEASON} {k:10} games {len(r)} optimum {int((r == 1).sum()):3} top10 {int((r <= 10).sum()):3} top100 {int((r <= 100).sum()):3} field-top3 {t3:3} | prize/entry mean ${pz.mean():,.1f} median ${np.median(pz):,.1f}", flush=True)
