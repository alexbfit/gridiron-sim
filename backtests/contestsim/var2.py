"""Field variants built from scenarios (own maps), 20K lineups each + exponential tail for the 1st / 10th lines."""
import pickle, sys, os, numpy as np
from multiprocessing import Pool
sys.path.insert(0, "/home/user/gridiron-sim/jobs")
import lib, cs_old, own_model, var1
STEP = 5; NPER = int(os.environ.get("NPER", 20000)); TK = 50

def sc_lines(Xc, P, n):
    """lines for an n-entry contest from a sample P (rows x 9) on draws Xc (players x d)."""
    m = len(P); S = Xc[P].sum(1); S = -np.sort(-S, axis=0)[:max(TK + 1, int(.01 * m) + 1)]
    u = S[TK]; beta = np.maximum(S[:TK].mean(0) - u, 1e-3); out = {}
    for a, k in lib.KTH.items():
        if a == "q90": continue
        R = k if k >= 1 else k * n                       # rank in the n-entry contest
        r = R * m / n                                     # rank in the sample
        out[a] = S[int(round(r)) - 1] if r >= TK / 2 else u + beta * np.log(TK * (n / m) / R)
    return out

def model_lines(Xp, pos, rows, owns, n, rng, **kw):
    Xs = Xp[:, ::STEP]; D = Xs.shape[1]; out = {a: np.empty(D, np.float32) for a in lib.KTH if a != "q90"}; S = len(owns)
    for s, own in enumerate(owns):
        F = cs_old.fitted_field(rows, own, 50000, NPER, rng, **kw); P = np.vectorize(pos.get)(F)
        for a0 in range(0, len(range(s, D, S)), 250):
            dr = np.arange(s, D, S)[a0:a0 + 250]; ln = sc_lines(Xs[:, dr], P, n)
            for a in out: out[a][dr] = ln[a]
    return out

def grade(ln, r):
    o = {}
    for a in ln:
        o["d_" + a] = float((ln[a] - r["lines"][a]).mean())
        o["pm_" + a] = float((r["T20"] >= ln[a][None, :]).mean()); o["pr_" + a] = float((r["T20"] >= r["lines"][a][None, :]).mean())
    return o

def ctx(W, sd):
    d, rows, owns, Xp, pos = var1.setup(W, sd); r = pickle.load(open(f"real2_{W}_{sd}.pkl", "rb"))
    ss = {}
    for p in d["fl"]["pl"]:
        k = d["byk"].get((p["name"], p["team"]))
        if k is not None and p.get("proj") == p.get("proj"): ss[k] = float(p["proj"])
    return dict(d=d, rows=rows, owns=owns, Xp=Xp, pos=pos, r=r, ss=ss, W=W, sd=sd)

def summ(res, lines=("q99", "q999", "t10", "first")):
    names = list(res[0][2])
    print(f"{'variant':26}" + "".join(f"{'d_'+k:>8}" for k in lines) + "  | odds model/real " + "".join(f"{k:>7}" for k in lines) + "  | per-week log-ratio sd q99 q999")
    for nm in names:
        v = [np.mean([x[2][nm]["d_" + k] for x in res]) for k in lines]
        rat = [np.sum([x[2][nm]["pm_" + a] for x in res]) / max(np.sum([x[2][nm]["pr_" + a] for x in res]), 1e-12) for a in lines]
        lr = [np.std([np.log(max(x[2][nm]["pm_" + a], 1e-5) / max(x[2][nm]["pr_" + a], 1e-5)) for x in res]) for a in ("q99", "q999")]
        print(f"{nm:26}" + "".join(f"{x:8.2f}" for x in v) + "  |                 " + "".join(f"{x:7.2f}" for x in rat) + "  |  " + " ".join(f"{x:.2f}" for x in lr))

def main(VARS, out, sds=(7,)):
    global _V; _V = VARS
    jobs = [(W, s) for W in range(3, 14) for s in sds]
    with Pool(3) as p: res = p.map(_run, jobs, chunksize=1)
    pickle.dump(res, open(out, "wb")); summ(res); return res

def _run(a):
    W, sd = a; c = ctx(W, sd); res = {}
    for nm, fn in _V.items():
        rng = np.random.default_rng(1000 * W + sd); owns, kw = fn(c, rng)
        res[nm] = grade(model_lines(c["Xp"], c["pos"], c["rows"], owns, c["r"]["n"], rng, **kw), c["r"])
    print(W, sd, {k: (round(v["d_q99"], 1), round(v["d_q999"], 1)) for k, v in res.items()}, flush=True)
    return (W, sd, res)
