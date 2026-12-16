"""Q524b: genlab_u with oracle means (meth orc<a>). Q426: genlab_x copy for the T3-75 main labs with env MINU / MAXTE (default live 4 / 2) -> t375p/pools/genlab_<cid>_<seed>_400_<meth>_u<MU>t<MT>.pkl.
T3-75 helper: offline builder copy on the SaberSim Milly labs (lab_<cid>.pkl); W = contest id; argv: means (ss,props,avg) seeds.
T3-55 helper: roadmap/gen.py (offline builder generator, RM3) with the candidate randomness z as a 4th job field.
Offline copy of the builder's candidate generator (jobs/build_lineups.py build loop) for the roadmap track, since the
lab can't reach the database. Per candidate: score = (0.6*proj + 0.4*sim_p85) * (1 + 0.15*N(0,1)*sim_sd/proj), MILP with
the builder's GPP rules (QB + 2 WR/TE, bring-back 1, no QB+own RB, no DST vs own players, max TE from the week's opts,
<=8 per game), min-uniq from the week's opts vs all prior candidates, and usage block at round(0.35 * n_cand).
Usage: gen.py  -> roadmap/gen/gen_<W>_<seed>_<n>.pkl for the job list in JOBS."""
import os, sys, pickle, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
import numpy as np
from scipy.optimize import milp, LinearConstraint, Bounds
from scipy.sparse import csr_matrix, vstack
from multiprocessing import Pool
C = paths.cache("weekly"); OUTD = "/home/user/t375p/pools"; MU = int(os.environ.get("MINU", 4)); MT = int(os.environ.get("MAXTE", 2)); TAG = f"_u{MU}t{MT}"

def orc_means(lab, meth):
    """meth 'orc<a>' (Q524b): the avg draws rescaled per player to mean (1-a) x avg mean + a x actual (act_fix if set)."""
    if meth.startswith("rn"):                                   # Q623: realistic improved means, precomputed by q623.py prep
        mu = pickle.load(open(f"/home/user/q623/mu_{lab['cid']}_{meth}.pkl", "rb"))
        return {i: np.asarray(lab["X"][i]["avg"], np.float32) * (max(mu[i], 0.1) / max(float(np.mean(lab["X"][i]["avg"])), 1e-6)) for i in lab["P"]}
    if meth.startswith("pw"):                                   # Q658: props weight w: per-draw mix (1-w) x SS draws + w x props draws
        w = float(meth[2:]); return {i: (1 - w) * np.asarray(lab["X"][i]["ss"], np.float32) + w * np.asarray(lab["X"][i]["props"], np.float32) for i in lab["P"]}
    if not meth.startswith("orc"): return {i: lab["X"][i][meth] for i in lab["P"]}
    a = float(meth[3:]); out = {}
    for i, p in lab["P"].items():
        x = np.asarray(lab["X"][i]["avg"], np.float32); m = float(x.mean()); act = (p.get("act_fix") if p.get("act_fix") is not None else p["act"]) or 0
        out[i] = x * (max((1 - a) * m + a * act, 0.1) / max(m, 1e-6))
    return out


def gen(arg):
    W, seed, n_cand = arg[:3]; meth = arg[3]; z = .15; f = f"{OUTD}/genlab_{W}_{seed}_{n_cand}_{meth}{TAG}.pkl"
    if os.path.exists(f): return f
    t0 = time.time(); lab = pickle.load(open(f"/home/user/t375b/labs/lab_{W}.pkl", "rb")); LIFT = float(os.environ.get("BOOM_LIFT", ".2")) if meth.endswith("L") else 0.0; M = orc_means(lab, meth[:-1] if meth.endswith("L") else meth); P = {i: dict(lab["P"][i], proj=float(np.mean(M[i]))) for i in lab["P"]}; o = dict(max_te=MT, no_qb_rb=True, no_dst_vs=True, min_uniq=MU)
    ids = [i for i in M if (P[i].get("status") or "").upper() not in ("O", "OUT", "IR", "D") and P[i]["salary"] and (P[i]["proj"] >= 3 or P[i]["pos"] == "DST")]
    X = np.stack([np.asarray(M[i], np.float32) for i in ids], 1).astype(float); n = len(ids)
    pos = np.array([P[i]["pos"] for i in ids]); sal = np.array([float(P[i]["salary"]) for i in ids]); team = np.array([P[i]["team"] for i in ids])
    opp = np.array([P[i]["opp"] for i in ids]); game = np.array([P[i]["game"] for i in ids]); proj = np.array([P[i]["proj"] for i in ids])
    p85 = np.percentile(X, 85, 0); sd = X.std(0); base = 0.6 * proj + 0.4 * p85
    if LIFT:   # Q647: live build_lineups.boom_lift on the lab draws (cheap RB/WR/TE <= $7K, proj >= 3; x 1 + a (pct rank of P(draw >= max(15, 4 sal/1K)) - .5))
        el = np.isin(pos, ["RB", "WR", "TE"]) & (sal <= 7000) & (proj >= 3); od = (X >= np.maximum(15.0, 4.0 * sal / 1000.0)[None, :]).mean(0)
        v = od[el]; rk = np.array([(np.sum(v < x) + (np.sum(v == x) + 1) / 2.0) / len(v) for x in v]); base = base.copy(); base[el] *= 1.0 + LIFT * (rk - 0.5)
    R = [np.ones(n), sal] + [(pos == p).astype(float) for p in ("QB", "RB", "WR", "TE", "DST")]; rl = [9, 0, 1, 2, 3, 1, 1]; rh = [9, 50000, 1, 3, 4, o.get("max_te", 2), 1]
    for g in set(game): R.append((game == g).astype(float)); rl.append(0); rh.append(8)
    for q in np.nonzero(pos == "QB")[0]:
        e = (np.arange(n) == q).astype(float)
        R.append(-2.0 * e + ((team == team[q]) & np.isin(pos, ["WR", "TE"]))); rl.append(0); rh.append(np.inf)
        R.append(-1.0 * e + ((team == opp[q]) & np.isin(pos, ["RB", "WR", "TE"]))); rl.append(0); rh.append(np.inf)
        if o.get("no_qb_rb"): R.append(1.0 * ((team == team[q]) & (pos == "RB")) + 3.0 * e); rl.append(-np.inf); rh.append(3)
    if o.get("no_dst_vs"):
        for d in np.nonzero(pos == "DST")[0]:
            R.append(1.0 * ((team == opp[d]) & (pos != "DST")) + 8.0 * (np.arange(n) == d)); rl.append(-np.inf); rh.append(8)
    A0 = csr_matrix(np.array(R)); rl, rh = np.array(rl, float), np.array(rh, float)
    rng = np.random.default_rng(seed); mu = 9 - int(o.get("min_uniq", 4)); ucap = max(1, round(0.35 * n_cand))
    prior, usage, ub = [], np.zeros(n), np.ones(n); out = []
    if os.path.exists(f + ".part"):   # resume from the checkpoint (new jitter stream from here on)
        pos = {i: k for k, i in enumerate(ids)}
        for c in pickle.load(open(f + ".part", "rb"))["cands"]:
            x = np.zeros(n); x[[pos[i] for i in c if i in pos]] = 1; prior.append(x); usage += x; out.append(c)
        ub[usage >= ucap] = 0; rng = np.random.default_rng(seed * 7919 + len(out)); print(f"  resume wk{W} seed {seed} n {n_cand} at {len(out)}", flush=True)
    for k in range(len(out), n_cand):
        sc = base * (1 + z * rng.standard_normal(n) * sd / np.maximum(proj, 1))
        act = []
        while True:   # lazy min-uniq: add only the prior candidates the current solution overlaps too much
            A = vstack([A0] + ([csr_matrix(np.array([prior[j] for j in act]))] if act else [])); lo = np.concatenate([rl, np.full(len(act), -np.inf)]); hi = np.concatenate([rh, np.full(len(act), mu)])
            r = milp(-sc, constraints=LinearConstraint(A, lo, hi), integrality=np.ones(n), bounds=Bounds(0, ub),
                     options={"time_limit": float(os.environ["MILP_TL"])} if os.environ.get("MILP_TL") else None)
            if getattr(r, "status", 0) == 1: print(f"  TIMELIMIT wk{W} {meth} cand {len(prior)}", flush=True)   # Q630: incumbent taken at the cap
            if r.x is None: break
            xx = (r.x > .5).astype(float); bad = [j for j, pv in enumerate(prior) if pv @ xx > mu and j not in act]
            if not bad: break
            act += bad
        if r.x is None: break
        x = (r.x > .5).astype(float); prior.append(x); usage += x; ub[usage >= ucap] = 0
        out.append(tuple(ids[j] for j in np.nonzero(x)[0]))
        if (k + 1) % 50 == 0: print(f"  wk{W} seed {seed} n {n_cand}: {k+1} at {time.time()-t0:.0f}s", flush=True); pickle.dump(dict(week=W, seed=seed, n_cand=n_cand, cands=out, partial=True), open(f + ".part", "wb"))
    pickle.dump(dict(week=W, seed=seed, n_cand=n_cand, cands=out, secs=time.time() - t0), open(f, "wb"))
    print(f"gen wk{W} seed {seed} n {n_cand}: {len(out)} cands in {time.time()-t0:.0f}s", flush=True); return f

WEEKS = (3, 4, 5, 6, 8, 10, 11, 12)
JOBS = [(W, s, 400) for W in WEEKS for s in (7, 11, 13, 17, 19)] + [(W, 7, 2000) for W in WEEKS] + [(W, s, 2000) for W in WEEKS for s in (11, 13)]
if __name__ == "__main__":
    import glob
    KF = os.environ.get("LABX_KIND")
    labs = sorted(int(os.path.basename(f)[4:-4]) for f in glob.glob("/home/user/t375b/labs/lab_*.pkl") if (not KF or KF in pickle.load(open(f, "rb")).get("kind", "")) and (not os.environ.get("LABX_FLAG") or pickle.load(open(f, "rb")).get(os.environ["LABX_FLAG"])))
    meths = sys.argv[1].split(",") if len(sys.argv) > 1 else ["avg"]; seeds = [int(x) for x in sys.argv[2].split(",")] if len(sys.argv) > 2 else [7, 11, 13]
    NC = int(sys.argv[3]) if len(sys.argv) > 3 else 400; jobs = [(W, s_, NC, m) for m in meths for s_ in seeds for W in labs]
    with Pool(int(os.environ.get("NW", 4))) as pool: list(pool.imap_unordered(gen, jobs))
