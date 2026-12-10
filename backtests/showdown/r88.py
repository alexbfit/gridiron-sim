"""Round 88 (queue Q54): weight each draw by how unpopular its optimum is. w_d = 1/(1 + modeled copies of draw d's optimum)^a,
a = 0 (plain near97), 0.5, 1. Weighted near97 count, then u1 150 picks, with and without cap5 (cap scaled 5 x NF/65K).
argv: season (props_synthk2, 65K sampled field, prize per $3,000 like R75) or lab <tag> (top-1% / 0.1% picks, full + 4 blocks)."""
import os, sys, json, pickle
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import replay
from select_lab import pick
from synth import LADDER
AS = (0, .5, 1.)
def wnear(X, L, mc, chunk=8000):
    S = X.shape[0]; best = np.full(S, -1e9, np.float32); arg = np.zeros(S, int)
    for a in range(0, len(L), chunk):
        T = replay.lscores(X, L[a:a + chunk]); m = T.max(1); j = T.argmax(1) + a; up = m > best; best[up] = m[up]; arg[up] = j[up]
    out = {a_: np.zeros(len(L)) for a_ in AS}; W = {a_: (1 / (1 + mc[arg])) ** a_ for a_ in AS}
    for a in range(0, len(L), chunk):
        H = (replay.lscores(X, L[a:a + chunk]) >= .97 * best[:, None]).astype(np.float32)
        for a_ in AS: out[a_][a:a + chunk] = W[a_] @ H
    return out
def sels(X, z, mc):
    nr = wnear(X, z["L"], mc); s = {}
    for a_ in AS:
        o = np.lexsort((-z["mean"], -nr[a_])); s[f"w{a_}"] = pick(o, z, None, 150, min_uniq=1); s[f"w{a_} cap5"] = pick(o, z, None, 150, min_uniq=1, mask=mc <= 5)
    return s
if __name__ == "__main__":
    if sys.argv[1] == "lab":
        import rules as R
        tag = sys.argv[2]; z = R.load(tag); pl, X = replay.load_inputs(tag); X = X[:10000]; mc = z["model_copies"]; N = z["real_copies"].sum(); agg = {}
        for XX in [X] + [X[k * 2500:(k + 1) * 2500] for k in range(4)]:
            for k, p in sels(XX, z, mc).items():
                r = np.sort(z["rank"][np.asarray(p)]); agg.setdefault(k, []).append((int((r <= .01 * N).sum()), int((r <= .001 * N).sum()), int(r[0]), int(r[1])))
        for k, v in agg.items():
            a = np.array(v); print(f"{tag} {k:9} top1% {a[:,0].tolist()} mean {a[:,0].mean():.1f} | top0.1% {a[:,1].mean():.1f} | best med {int(np.median(a[:,2]))} | 2nd med {int(np.median(a[:,3]))}", flush=True)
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
        lg = (z["mean"] - z["mean"].max()) / 4.0 - (50000 - sal) / 1000 * 1.0; pf = np.exp(lg - lg.max()); pf /= pf.sum(); mc = pf * NF
        cnt = np.bincount(np.random.default_rng(75).choice(len(pf), size=NF, p=pf), minlength=len(pf)); fA = np.sort(np.repeat(A, cnt))[::-1]
        above = np.searchsorted(-fA, -A - 0.005, side="right"); tie = np.searchsorted(-fA, -A + 0.005, side="right") - above
        prize = (CUM[np.minimum(above + tie + 1, len(CUM) - 1)] - CUM[np.minimum(above, len(CUM) - 1)]) / (tie + 1)
        res[g] = {k: (int(ar[p].min()), float(prize[p].sum())) for k, p in sels(v["X"], z, mc).items()}; print(g, flush=True)
    for k in next(iter(res.values())):
        r = np.array([res[g][k][0] for g in res]); pz = np.array([res[g][k][1] for g in res])
        print(f"{SEASON} {k:9} games {len(r)} optimum {int((r == 1).sum()):3} top10 {int((r <= 10).sum()):3} | prize mean ${pz.mean():,.0f} median ${np.median(pz):,.0f}", flush=True)
