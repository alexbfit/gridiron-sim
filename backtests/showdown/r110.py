"""Round 110 (Q90 + Q91): Showdown portfolio construction for 150 entries.
base: near97 u1. cov97 / cov99: greedy draw coverage (each next lineup covers the most not-yet-covered draws where it is within
97% / 99% of that draw's best; ties by near97 order), candidates = near97 top 5000. cpt: captains allocated by the sim's
optimal-captain frequency (150 x share, floor 3 for share > 3%), near97 order within captain.
argv: season (props_synthk2, 65K sampled field prize per $3,000 like R75) | lab <tag> (top-1% / 0.1% picks, full + 4 blocks)."""
import os, sys, json, pickle, collections
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import replay
from select_lab import pick
from synth import LADDER
def hitmat(X, L, chunk=8000):
    S = X.shape[0]; best = np.full(S, -1e9, np.float32); arg = np.zeros(S, int)
    for a in range(0, len(L), chunk):
        T = replay.lscores(X, L[a:a + chunk]); m = T.max(1); j = T.argmax(1) + a; up = m > best; best[up] = m[up]; arg[up] = j[up]
    return best, arg
def sels(X, z):
    L = z["L"]; best, arg = hitmat(X, L); nr = np.zeros(len(L))
    for a in range(0, len(L), 8000): nr[a:a + 8000] = (replay.lscores(X, L[a:a + 8000]) >= .97 * best[:, None]).sum(0)
    on = np.lexsort((-z["mean"], -nr)); s = {"base": pick(on, z, None, 150, min_uniq=1)}
    C = on[:5000]; T = replay.lscores(X, L[C])
    for f in (.97, .99):
        H = (T >= f * best[:, None]).astype(np.float32); unc = np.ones(X.shape[0], np.float32); out = []; used = np.zeros(len(C), bool)
        for _ in range(150):
            g = unc @ H; g[used] = -1; k = int(np.argmax(g)); used[k] = True; out.append(int(C[k])); unc *= 1 - H[:, k]
            if unc.sum() == 0: unc[:] = 1
        s[f"cov{int(f*100)}"] = out
    cc = collections.Counter(L[arg, 0]); S = X.shape[0]; sh = {c: n / S for c, n in cc.items()}
    alloc = {c: max(3 if v > .03 else 0, int(round(150 * v))) for c, v in sh.items()}; tot = sum(alloc.values())
    alloc = {c: n * 150 / tot for c, n in alloc.items()}; alloc = {c: int(np.floor(n)) for c, n in alloc.items()}
    rest = 150 - sum(alloc.values()); 
    for c in sorted(sh, key=lambda c: -sh[c])[:rest]: alloc[c] += 1
    out = []
    for c, n in alloc.items():
        if n: out += pick(on, z, None, n, min_uniq=1, mask=L[:, 0] == c)
    s["cpt"] = out[:150]
    return s
if __name__ == "__main__":
    if sys.argv[1] == "lab":
        import rules as R
        tag = sys.argv[2]; z = R.load(tag); pl, X = replay.load_inputs(tag); X = X[:10000]; N = z["real_copies"].sum(); agg = {}
        for XX in [X] + [X[k * 2500:(k + 1) * 2500] for k in range(4)]:
            for k, p in sels(XX, z).items():
                r = np.sort(z["rank"][np.asarray(p)]); agg.setdefault(k, []).append((int((r <= .01 * N).sum()), int((r <= .001 * N).sum()), int(r[0]), int(r[1])))
        for k, v in agg.items():
            a = np.array(v); print(f"{tag} {k:6} top1% {a[:,0].tolist()} mean {a[:,0].mean():.1f} | top0.1% {a[:,1].mean():.1f} | best med {int(np.median(a[:,2]))} | 2nd med {int(np.median(a[:,3]))}", flush=True)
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
        res[g] = {k: (int(ar[p].min()), float(prize[p].sum()), int((above[p] < 3).any())) for k, p in sels(v["X"], z).items()}; print(g, flush=True)
    for k in next(iter(res.values())):
        r = np.array([res[g][k][0] for g in res]); pz = np.array([res[g][k][1] for g in res]); t3 = sum(res[g][k][2] for g in res)
        print(f"{SEASON} {k:6} games {len(r)} optimum {int((r == 1).sum()):3} top10 {int((r <= 10).sum()):3} top100 {int((r <= 100).sum()):3} field-top3 {t3:3} | prize mean ${pz.mean():,.0f} median ${np.median(pz):,.0f}", flush=True)
