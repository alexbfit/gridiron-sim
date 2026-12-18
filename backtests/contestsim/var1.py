"""Model-field variants vs the real field's per-draw lines."""
import pickle, sys, os, numpy as np
from multiprocessing import Pool
sys.path.insert(0, "/home/user/gridiron-sim/jobs")
import lib, cs_old, own_model

def pj(v):
    pr = v.get("props")
    return float(pr) if pr not in (None, "", 0) and pr == pr else float(v.get("proj") or 0)

def setup(W, sd):
    d = lib.load(W, sd); pool = d["pool"]
    ids = [k for k, v in pool.items() if k in d["X"] and v.get("salary") and v["pos"] in ("QB", "RB", "WR", "TE", "DST") and (v.get("status") or "") not in ("O", "OUT", "IR", "D")]
    rows = [dict(site_player_id=k, position=pool[k]["pos"], team=pool[k]["team"], opponent=pool[k]["opp"], salary=pool[k]["salary"],
                 mean=float(d["X"][k].mean())) for k in ids]
    realown = {}
    for p in d["fl"]["pl"]:
        k = d["byk"].get((p["name"], p["team"]))
        if k is not None: realown[k] = float(p.get("actual_own_milly") or 0)
    owns = {"heur": {k: float(pool[k].get("own") or 0) for k in ids},
            "trained": own_model.predict(rows, lambda r: r["mean"]),
            "real": {k: realown.get(k, 0.0) for k in ids}}
    Xp = np.stack([d["X"][k] for k in ids]); pos = {k: j for j, k in enumerate(ids)}
    return d, rows, owns, Xp, pos

def sample(rows, own, n, rng, **kw):
    out = []
    while sum(map(len, out)) < n:
        out.append(cs_old.fitted_field(rows, own, 50000, 20000, rng, **kw))
    return np.concatenate(out)[:n]

def grade(ln, r):
    """model lines vs real lines + entered-20 odds under each."""
    o = {}
    for a in lib.KTH:
        o["d_" + a] = float((ln[a] - r["lines"][a]).mean())
        if a != "q90":
            pm = float((r["T20"] >= ln[a][None, :]).mean()); pr = float((r["T20"] >= r["lines"][a][None, :]).mean())
            o["pm_" + a], o["pr_" + a] = pm, pr
    return o

STEP = 5
VARS = {"heur": ("heur", {}), "trained": ("trained", {}), "real": ("real", {}),
        }

def run(a):
    W, sd = a; d, rows, owns, Xp, pos = setup(W, sd); r = pickle.load(open(f"real_{W}_{sd}.pkl", "rb")); res = {}
    r["lines"] = {k: v[::STEP] for k, v in r["lines"].items()}; r["T20"] = r["T20"][:, ::STEP]
    for nm, (ow, kw) in VARS.items():
        rng = np.random.default_rng(1000 * W + sd)
        F = sample(rows, owns[ow], r["n"], rng, **kw); P = np.vectorize(pos.get)(F)
        ln, st = lib.lines(Xp[:, ::STEP], P, r["n"]); res[nm] = dict(grade(ln, r), **{"st_" + k: v for k, v in st.items()})
    res["_real_st"] = r["st"]
    print(W, sd, {k: (round(v["d_q99"], 1), round(v["d_q999"], 1), round(v["d_first"], 1)) for k, v in res.items() if k[0] != "_"}, flush=True)
    return (W, sd, res)

def summ(res, keys=("d_q90", "d_q99", "d_q999", "d_t10", "d_first")):
    names = [k for k in res[0][2] if k[0] != "_"]
    print(f"{'variant':18}" + "".join(f"{k:>8}" for k in keys) + "   odds model/real: q99  q999   t10  first | mean m99 sd uniq")
    rs = np.mean([[x[2]["_real_st"][k] for k in ("mean", "m99", "sd", "uniq")] for x in res], 0)
    for nm in names:
        v = [np.mean([x[2][nm][k] for x in res]) for k in keys]
        rat = [np.sum([x[2][nm]["pm_" + a] for x in res]) / max(np.sum([x[2][nm]["pr_" + a] for x in res]), 1e-12) for a in ("q99", "q999", "t10", "first")]
        st = [np.mean([x[2][nm]["st_" + k] for x in res]) for k in ("mean", "m99", "sd", "uniq")]
        print(f"{nm:18}" + "".join(f"{x:8.2f}" for x in v) + "                   " + "".join(f"{x:6.2f}" for x in rat) + " | " + " ".join(f"{x:.2f}" for x in st))
    print("real field stats", rs)

if __name__ == "__main__":
    sds = [int(s) for s in os.environ.get("SDS", "7").split(",")]
    jobs = [(W, s) for W in range(3, 14) for s in sds]
    with Pool(3) as p: res = p.map(run, jobs, chunksize=1)
    pickle.dump(res, open(sys.argv[1] if len(sys.argv) > 1 else "var1.pkl", "wb")); summ(res)
