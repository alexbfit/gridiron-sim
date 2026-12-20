"""Lab eval of the new odds core: modeled-field odds of the entered 20 vs exact odds against the real field (same draws)."""
import pickle, sys, os, numpy as np
from multiprocessing import Pool
sys.path.insert(0, "/home/user/gridiron-sim/jobs")
import lib, cs_old, cs_new, own_model, var1, var2
MET = ("p_top1pct", "p_top01", "p_top10", "p_first", "e_prize", "finish_pct")
NS = {"QB": .77, "RB": 1.24, "WR": 1.03, "TE": .74, "DST": .67}
def pay_for(n): return cs_old.payout_fn("pa", n, 3.0)
def blendproj(c): return {r["site_player_id"]: float(c["d"]["pool"][r["site_player_id"]].get("proj") or 0) for r in c["rows"]}
def own_from(c, vals): return own_model.predict(c["rows"], lambda r: vals[r["site_player_id"]])
def noisy(c, g, vals, mult): return {r["site_player_id"]: max(vals[r["site_player_id"]] + g.normal(0, NS[r["position"]] * mult), .1) for r in c["rows"]}
def run(a):
    W, sd = a; c = var2.ctx(W, sd); r = c["r"]; n = r["n"]; pay = pay_for(n); Xs = np.ascontiguousarray(c["Xp"][:, ::5]); res = {}
    res["_real"] = cs_new.exact_odds(r["ahead20"], n, pay)
    for nm, fn in _V.items():
        rng = np.random.default_rng(1000 * W + sd); owns, kw = fn(c, rng); tots = []
        for own in owns:
            F = cs_old.fitted_field(c["rows"], own, 50000, NPER, rng, **kw); P = np.vectorize(c["pos"].get)(F)
            tots.append(lambda dr, P=P: Xs[:, dr][P].sum(1))
        res[nm] = cs_new.odds_core(r["T20"], tots, n, pay)
    print(W, sd, {k: round(float(v["p_top01"].sum()), 3) for k, v in res.items()}, flush=True)
    return (W, sd, {k: {m: float(v[m].sum()) for m in MET} for k, v in res.items()})
def summ(res):
    names = [k for k in res[0][2] if k != "_real"]
    print(f"{'variant':22} model/real (sum over weeks)" + "".join(f"{m:>10}" for m in MET[:5]) + "   | geo-mean per week: top1% top0.1%  | sd log ratio")
    for nm in names:
        rat = [sum(x[2][nm][m] for x in res) / max(sum(x[2]["_real"][m] for x in res), 1e-12) for m in MET[:5]]
        lr = [[np.log(max(x[2][nm][m], 1e-6) / max(x[2]["_real"][m], 1e-6)) for x in res] for m in ("p_top1pct", "p_top01")]
        print(f"{nm:22}                            " + "".join(f"{x:10.2f}" for x in rat) + "   |   %.2f %.2f  | %.2f %.2f" % (np.exp(np.mean(lr[0])), np.exp(np.mean(lr[1])), np.std(lr[0]), np.std(lr[1])))
    print("real-field expected per 20 entries per week:", {m: round(float(np.mean([x[2]["_real"][m] for x in res])), 4) for m in MET})
def main(V, out, sds=(7,), nper=20000):
    global _V, NPER; _V = V; NPER = nper
    jobs = [(W, s) for W in range(3, 14) for s in sds]
    with Pool(3) as p: res = p.map(run, jobs, chunksize=1)
    pickle.dump(res, open(out, "wb")); summ(res); return res
if __name__ == "__main__":
    V = {"old_heur": lambda c, g: ([c["owns"]["heur"]], {}),
         "live_trained_f100": lambda c, g: ([c["owns"]["trained"]], {}),
         "blend": lambda c, g: ([own_from(c, blendproj(c))], {}),
         "blend_n1_S4": lambda c, g: ([own_from(c, noisy(c, g, blendproj(c), 1.0)) for _ in range(4)], {}),
         "blend_n2_S4": lambda c, g: ([own_from(c, noisy(c, g, blendproj(c), 2.0)) for _ in range(4)], {}),
         "real_own": lambda c, g: ([c["owns"]["real"]], {})}
    main(V, "ev3a.pkl")
